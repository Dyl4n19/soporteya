import { watchAdminSession } from './idle-session.js'

async function sessionRequest(method) {
  const csrf = document.cookie.split('; ').find(value => value.startsWith('csrftoken='))?.split('=')[1] || ''
  const response = await fetch('/admin/sesion/', {
    method,
    credentials: 'same-origin',
    headers: method === 'POST' ? { 'X-CSRFToken': decodeURIComponent(csrf) } : {},
  })
  if (!response.ok) {
    const error = new Error('No se pudo verificar la sesión')
    error.status = response.status
    throw error
  }
  return response.json()
}

watchAdminSession({
  read: () => sessionRequest('GET'),
  renew: () => sessionRequest('POST'),
  expired: () => window.location.assign('/admin/login/?expired=1'),
})
