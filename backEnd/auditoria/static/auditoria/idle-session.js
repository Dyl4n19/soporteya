export function watchAdminSession({ read, renew, expired }) {
  let deadline = 0
  let warningSeconds = 60
  let lastRenewal = 0
  let stopped = false
  let busy = false
  let dialog = null
  let message = null
  let continueButton = null
  let previousFocus = null

  function hideWarning() {
    if (!dialog) return
    dialog.remove()
    dialog = null
    if (previousFocus?.isConnected) previousFocus.focus()
  }

  function dispose() {
    stopped = true
    clearInterval(timer)
    for (const name of ['pointerdown', 'keydown', 'scroll']) {
      window.removeEventListener(name, activity, true)
    }
    window.removeEventListener('focus', check)
    document.removeEventListener('visibilitychange', visible)
    hideWarning()
  }

  async function synchronize(continuing = false) {
    if (stopped || busy) return
    busy = true
    try {
      const state = await (continuing ? renew() : read())
      if (stopped) return
      if (!state.protegida) {
        dispose()
        return
      }
      deadline = performance.now() + state.restantes * 1000
      warningSeconds = state.aviso
      if (continuing) {
        lastRenewal = performance.now()
        hideWarning()
      }
    } catch (error) {
      if (stopped) return
      if (error.status === 401) {
        dispose()
        expired()
      } else if (dialog) {
        message.textContent = 'No se pudo comprobar la sesión. Intenta continuar nuevamente.'
      }
    } finally {
      busy = false
      if (continueButton) continueButton.disabled = false
    }
  }

  function showWarning(seconds) {
    if (!dialog) {
      previousFocus = document.activeElement
      dialog = document.createElement('div')
      dialog.className = 'idle-session-overlay'
      const panel = document.createElement('section')
      panel.className = 'idle-session-dialog'
      panel.setAttribute('role', 'alertdialog')
      panel.setAttribute('aria-modal', 'true')
      panel.setAttribute('aria-labelledby', 'idle-session-title')
      panel.setAttribute('aria-describedby', 'idle-session-message')
      const title = document.createElement('h2')
      title.id = 'idle-session-title'
      title.textContent = 'Tu sesión está por vencer'
      message = document.createElement('p')
      message.id = 'idle-session-message'
      continueButton = document.createElement('button')
      continueButton.type = 'button'
      continueButton.textContent = 'Continuar sesión'
      continueButton.addEventListener('click', () => {
        continueButton.disabled = true
        synchronize(true)
      })
      panel.addEventListener('keydown', event => {
        if (event.key === 'Tab') {
          event.preventDefault()
          continueButton.focus()
        }
      })
      panel.append(title, message, continueButton)
      dialog.append(panel)
      document.body.append(dialog)
      continueButton.focus()
    }
    message.textContent = seconds > 0
      ? `Por inactividad, el acceso terminará en ${seconds} segundos. Confirma para seguir trabajando.`
      : 'Comprobando el vencimiento de la sesión…'
  }

  function activity(event) {
    if (!event.isTrusted || dialog || stopped || !deadline) return
    if (performance.now() >= deadline) {
      synchronize()
      return
    }
    if (performance.now() - lastRenewal >= 30000) synchronize(true)
  }

  function check() { synchronize() }
  function visible() { if (document.visibilityState === 'visible') synchronize() }
  let ticks = 0
  const timer = setInterval(() => {
    if (stopped) return
    ticks += 1
    if (deadline) {
      const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000))
      if (seconds <= warningSeconds) showWarning(seconds)
      if (seconds === 0) synchronize()
    }
    if (ticks % 15 === 0) synchronize()
  }, 1000)
  for (const name of ['pointerdown', 'keydown', 'scroll']) {
    window.addEventListener(name, activity, { capture: true, passive: true })
  }
  window.addEventListener('focus', check)
  document.addEventListener('visibilitychange', visible)
  synchronize()
  return dispose
}
