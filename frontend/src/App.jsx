import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, apiAll, ensureCsrf } from './api'
import { watchAdminSession } from '../../backEnd/auditoria/static/auditoria/idle-session'
import '../../backEnd/auditoria/static/auditoria/idle-session.css'

const AuthContext = createContext(null)
const useAuth = () => useContext(AuthContext)

const fieldNames = { username: 'Usuario', password: 'Contraseña', empresa_id: 'Empresa', categoria_id: 'Categoría', tecnico_id: 'Técnico', titulo: 'Título', descripcion: 'Descripción', prioridad: 'Prioridad', rut: 'RUT', razon_social: 'Razón social', plan: 'Plan', nombre: 'Nombre', email: 'Correo', horas_sla: 'Horas SLA', activo: 'Activo', texto: 'Comentario' }

function ErrorNotice({ error }) {
  if (!error) return null
  const comment = error.field?.match(/^comentarios\.(\d+)\.texto$/)
  const label = comment ? `Comentario ${Number(comment[1]) + 1}` : fieldNames[error.field]
  return <div role="alert" className="alert error">{label ? `${label}: ` : ''}{error.message || String(error)}</div>
}

function Pagination({ page, count, next, onPage, label }) {
  return <div className="actions history-pagination" aria-label={`Páginas de ${label}`}>
    <button type="button" className="secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>Anterior</button>
    <span>Página {page} · {count} registros</span>
    <button type="button" className="secondary" disabled={!next} onClick={() => onPage(page + 1)}>Siguiente</button>
  </div>
}

function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined)
  useEffect(() => { ensureCsrf().then(() => api('/auth/me/')).then(setUser).catch(() => setUser(null)) }, [])
  useEffect(() => {
    if (!user) return
    return watchAdminSession({
      read: () => api('/auth/admin-session/'),
      renew: () => api('/auth/admin-session/', { method: 'POST' }),
      expired: () => window.location.assign('/login?expired=1'),
    })
  }, [user])
  const value = useMemo(() => ({ user, async login(username, password) { await ensureCsrf(); setUser(await api('/auth/login/', { method: 'POST', body: JSON.stringify({ username, password }) })) }, async logout() { await api('/auth/logout/', { method: 'POST' }); setUser(null) } }), [user])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

function Login() {
  const location = useLocation()
  const { user, login } = useAuth(); const nav = useNavigate(); const [form, setForm] = useState({ username: '', password: '' }); const [error, setError] = useState(null); const [loading, setLoading] = useState(false)
  if (user) return <Navigate to="/" />
  async function submit(e) { e.preventDefault(); setLoading(true); setError(null); try { await login(form.username, form.password); nav('/') } catch (e) { setError(e) } finally { setLoading(false) } }
  return <main className="login-shell"><section className="login-card"><div className="brand-mark">SY</div><h1>SoporteYa</h1><p>Centro de gestión de soporte TI</p><form onSubmit={submit}>{location.search.includes('expired=1') && <p role="status">Tu sesión venció por inactividad. Inicia sesión nuevamente.</p>}<label>Usuario<input required value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} /></label><label>Contraseña<input required type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></label><ErrorNotice error={error} /><button disabled={loading}>{loading ? 'Ingresando…' : 'Ingresar'}</button></form></section></main>
}

function Protected({ children }) { const { user } = useAuth(); if (user === undefined) return <div className="center">Cargando sesión…</div>; return user ? children : <Navigate to="/login" /> }

function SupervisorRoutes() {
  const { user } = useAuth()
  return user.role === 'SUPERVISOR' ? <Outlet /> : <Navigate to="/tickets" replace />
}

function Layout({ children }) {
  const { user, logout } = useAuth(); const loc = useLocation(); const [logoutError, setLogoutError] = useState(null)
  const links = [['/', 'Resumen'], ['/tickets', 'Tickets']]
  if (user.role === 'SUPERVISOR') {
    links.push(['/empresas', 'Empresas'], ['/categorias', 'Categorías'], ['/tecnicos', 'Técnicos'], ['/reporte', 'Reporte SLA'], ['/historial', 'Historial'])
  }
  return <div className="app-shell"><aside><div className="logo"><span>SY</span><div><strong>SoporteYa</strong><small>Mesa de ayuda TI</small></div></div><nav>{links.map(([to, label]) => <Link key={to} className={loc.pathname === to ? 'active' : ''} to={to}>{label}</Link>)}</nav><div className="profile"><strong>{user.name || user.username}</strong><small>{user.role}</small><button className="ghost" onClick={() => logout().catch(setLogoutError)}>Cerrar sesión</button></div></aside><main className="content"><ErrorNotice error={logoutError} />{children}</main></div>
}

function HolidayCard({ data, error }) {
  const feriados = data?.feriados || []
  return <section className="panel holiday-card">
    <div className="holiday-card-header"><div><span className="holiday-icon" aria-hidden="true">✦</span><div><p className="eyebrow">Calendario de Chile</p><h2>Próximos feriados</h2></div></div><span className="holiday-source">Nager.Date</span></div>
    {error && <p className="holiday-status warning">No se pudo cargar el calendario en este momento.</p>}
    {data?.usa_cache_antigua && <p className="holiday-status warning">Mostrando la última copia disponible del calendario.</p>}
    {data && !data.disponible && <p className="holiday-status warning">Calendario parcial: el SLA excluye fines de semana, pero puede no incluir todos los feriados.</p>}
    {feriados.length ? <ul className="holiday-list">{feriados.slice(0, 4).map(item => <li key={item.fecha}><time dateTime={item.fecha}>{new Date(`${item.fecha}T12:00:00`).toLocaleDateString('es-CL', { day: '2-digit', month: 'short' })}</time><span>{item.nombre}</span></li>)}</ul> : !error && <p className="empty holiday-empty">{data ? 'No hay feriados próximos para mostrar.' : 'Cargando calendario…'}</p>}
    <p className="holiday-caption">El SLA se pausa los fines de semana y feriados nacionales.</p>
    {data?.actualizado && <small className="holiday-updated">Calendario actualizado {new Date(data.actualizado).toLocaleDateString('es-CL')}</small>}
  </section>
}

function Dashboard() {
  const { user } = useAuth()
  const [tickets, setTickets] = useState([])
  const [calendar, setCalendar] = useState(null)
  const [calendarError, setCalendarError] = useState('')
  useEffect(() => {
    let active = true
    const loadTickets = () => apiAll('/tickets/').then(rows => { if (active) setTickets(rows) }).catch(() => {})
    loadTickets()
    const timer = setInterval(loadTickets, 60000)
    return () => { active = false; clearInterval(timer) }
  }, [])
  useEffect(() => { api('/feriados/').then(setCalendar).catch(error => setCalendarError(error.message)) }, [])
  const count = state => tickets.filter(t => t.estado === state).length
  const nearLimit = tickets.filter(ticket => ticket.sla_por_vencer)
  return <><header><div><p className="eyebrow">Panel operativo</p><h1>Resumen de soporte</h1><p>Visión rápida de la carga y el estado de atención.</p></div>{user.role === 'SUPERVISOR' && <Link className="button" to="/tickets/nuevo">Nuevo ticket</Link>}</header><section className="stats">{[['Abiertos', count('ABIERTO')], ['En progreso', count('EN_PROGRESO')], ['Por vencer', nearLimit.length], ['Total', tickets.length]].map(([x, n]) => <article className={x === 'Por vencer' && n ? 'sla-stat' : ''} key={x}><small>{x}</small><strong>{n}</strong></article>)}</section><HolidayCard data={calendar} error={calendarError} />{user.role === 'SUPERVISOR' && nearLimit.length > 0 && <section className="panel sla-alert"><h2>Atención: SLA próximo a vencer</h2><p>{nearLimit.length === 1 ? 'Hay un ticket con menos del 25 % de su plazo restante.' : `Hay ${nearLimit.length} tickets con menos del 25 % de su plazo restante.`}</p><TicketTable rows={nearLimit} /></section>}<section className="panel"><h2>Tickets recientes</h2><TicketTable rows={tickets.slice(0, 6)} /></section></>
}

function TicketTable({ rows }) { return <div className="table-wrap"><table><thead><tr><th>ID</th><th>Título</th><th>Empresa</th><th>Prioridad</th><th>Estado</th><th>SLA</th><th></th></tr></thead><tbody>{rows.map(t => <tr key={t.id_ticket}><td>#{t.id_ticket}</td><td>{t.titulo}</td><td>{t.empresa_nombre}</td><td><span className={`badge ${t.prioridad.toLowerCase()}`}>{t.prioridad}</span></td><td>{t.estado.replace('_', ' ')}</td><td>{t.vencido ? <span className="badge sla-overdue">Vencido</span> : t.sla_por_vencer ? <span className="badge sla-warning">Por vencer</span> : <span>En plazo</span>}</td><td><Link to={`/tickets/${t.id_ticket}`}>Ver</Link></td></tr>)}</tbody></table>{!rows.length && <p className="empty">No hay registros.</p>}</div> }

function Tickets() {
  const { user } = useAuth()
  const [data, setData] = useState({ count: 0, next: null, results: [] })
  const [q, setQ] = useState('')
  const [estado, setEstado] = useState('')
  const [error, setError] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    const query = new URLSearchParams({ search: q, estado, page, page_size: 10 })
    api(`/tickets/?${query}`).then(result => { if (active) setData(result) })
      .catch(err => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [q, estado, page])
  return <><header><div><p className="eyebrow">Operación principal</p><h1>Tickets</h1></div>{user.role === 'SUPERVISOR' && <Link className="button" to="/tickets/nuevo">Crear ticket</Link>}</header><ErrorNotice error={error} /><div className="filters"><input aria-label="Buscar tickets" placeholder="Buscar…" value={q} onChange={e => { setQ(e.target.value); setPage(1) }} /><select aria-label="Filtrar por estado" value={estado} onChange={e => { setEstado(e.target.value); setPage(1) }}><option value="">Todos los estados</option>{['ABIERTO','ASIGNADO','EN_PROGRESO','RESUELTO','CERRADO'].map(x => <option key={x}>{x}</option>)}</select></div><section className="panel" aria-busy={loading}>{loading ? <p className="center" role="status">Cargando tickets…</p> : <TicketTable rows={data.results} />}{!error && !loading && <Pagination page={page} count={data.count} next={data.next} onPage={setPage} label="tickets" />}</section></>
}

function TicketProgress({ state }) {
  const steps = ['ABIERTO', 'ASIGNADO', 'EN_PROGRESO', 'RESUELTO', 'CERRADO']
  const current = steps.indexOf(state)
  return <ol className="ticket-progress" aria-label="Progreso del ticket">
    {steps.map((step, index) => <li className={index < current ? 'complete' : index === current ? 'current' : ''} aria-current={index === current ? 'step' : undefined} key={step}>
      <span className="progress-dot" aria-hidden="true">{index < current ? '✓' : index + 1}</span>
      <span>{step.replaceAll('_', ' ')}</span>
    </li>)}
  </ol>
}

function TicketForm() {
  const nav = useNavigate()
  const { id } = useParams()
  const [opts, setOpts] = useState({ empresas: [], categorias: [], tecnicos: [] })
  const [form, setForm] = useState({ empresa_id: '', categoria_id: '', tecnico_id: '', titulo: '', descripcion: '', prioridad: 'MEDIA', comentarios: [''] })
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    Promise.all([apiAll('/empresas/'), apiAll('/categorias/'), apiAll('/tecnicos/?activo=true')])
      .then(([empresas, categorias, tecnicos]) => setOpts({ empresas, categorias, tecnicos }))
      .catch(setError)
    if (id) api(`/tickets/${id}/`).then(ticket => {
      if (ticket.estado !== 'ABIERTO') { nav(`/tickets/${id}`, { replace: true }); return }
      setForm({ empresa_id: ticket.empresa_id, categoria_id: ticket.categoria_id, tecnico_id: ticket.tecnico_id || '', titulo: ticket.titulo, descripcion: ticket.descripcion, prioridad: ticket.prioridad, comentarios: [''] })
    }).catch(setError)
  }, [id, nav])
  async function save(e) {
    e.preventDefault(); setSaving(true); setError(null)
    try {
      const body = { ...form, empresa_id: +form.empresa_id, categoria_id: +form.categoria_id, tecnico_id: form.tecnico_id ? +form.tecnico_id : null, comentarios: form.comentarios.filter(x => x.trim()).map(texto => ({ texto })) }
      const ticket = await api(id ? `/tickets/${id}/` : '/tickets/', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) })
      nav(`/tickets/${ticket.id_ticket}`)
    } catch (e) { setError(e) } finally { setSaving(false) }
  }
  return <><header><div><p className="eyebrow">{id ? 'Edición y asignación' : 'Nueva solicitud'}</p><h1>{id ? `Editar ticket #${id}` : 'Crear ticket'}</h1></div></header><section className="panel form-panel"><form onSubmit={save}><div className="grid two"><Select label="Empresa" items={opts.empresas} valueKey="id_empresa" labelKey="razon_social" value={form.empresa_id} onChange={v => setForm({ ...form, empresa_id: v })} /><Select label="Categoría" items={opts.categorias} valueKey="id_categoria" labelKey="nombre" value={form.categoria_id} onChange={v => setForm({ ...form, categoria_id: v })} /><Select label="Técnico (opcional)" items={opts.tecnicos} valueKey="id_tecnico" labelKey="nombre" value={form.tecnico_id} required={false} onChange={v => setForm({ ...form, tecnico_id: v })} /><label>Prioridad<select value={form.prioridad} onChange={e => setForm({ ...form, prioridad: e.target.value })}>{['BAJA','MEDIA','ALTA','CRITICA'].map(x => <option key={x}>{x}</option>)}</select></label></div><label>Título<input minLength="5" maxLength="150" required value={form.titulo} onChange={e => setForm({ ...form, titulo: e.target.value })} /></label><label>Descripción<textarea minLength="10" required rows="5" value={form.descripcion} onChange={e => setForm({ ...form, descripcion: e.target.value })} /></label><h2>{id ? 'Agregar comentarios' : 'Comentarios iniciales'}</h2>{form.comentarios.map((text, index) => <label key={index}>Comentario {index + 1}<textarea minLength="2" maxLength="4000" value={text} onChange={e => setForm({ ...form, comentarios: form.comentarios.map((value, i) => i === index ? e.target.value : value) })} /></label>)}<button className="secondary" type="button" onClick={() => setForm({ ...form, comentarios: [...form.comentarios, ''] })}>Agregar otro comentario</button><ErrorNotice error={error} /><div className="actions"><Link className="button secondary" to={id ? `/tickets/${id}` : '/tickets'}>Cancelar</Link><button disabled={saving}>{saving ? 'Guardando…' : 'Guardar ticket'}</button></div></form></section></>
}

function Select({label,items,valueKey,labelKey,value,onChange,required=true}) { return <label>{label}<select required={required} value={value} onChange={e=>onChange(e.target.value)}><option value="">Seleccione…</option>{items.map(x=><option key={x[valueKey]} value={x[valueKey]}>{x[labelKey]}</option>)}</select></label> }

function TicketDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const nav = useNavigate()
  const [t, setT] = useState(null)
  const [text, setText] = useState('')
  const [editing, setEditing] = useState(null)
  const [editText, setEditText] = useState('')
  const [error, setError] = useState('')
  const load = () => api(`/tickets/${id}/`).then(setT).catch(e => setError(e.message))
  useEffect(() => { load() }, [id])
  async function mutate(path, method, body) {
    setError('')
    try { await api(`/tickets/${id}/${path}`, { method, ...(body ? { body: JSON.stringify(body) } : {}) }); await load(); return true }
    catch (e) { setError(e.message); return false }
  }
  async function comment(e) { e.preventDefault(); if (await mutate('comentarios/', 'POST', { texto: text })) setText('') }
  async function saveComment(e) { e.preventDefault(); if (await mutate(`comentarios/${editing}/`, 'PUT', { texto: editText })) setEditing(null) }
  async function removeTicket() {
    if (!confirm('¿Eliminar este ticket abierto y sus comentarios?')) return
    try { await api(`/tickets/${id}/`, { method: 'DELETE' }); nav('/tickets') } catch (e) { setError(e.message) }
  }
  if (!t) return <div className="center">{error || 'Cargando…'}</div>
  const supervisor = user.role === 'SUPERVISOR'
  const next = { ABIERTO: ['ASIGNADO'], ASIGNADO: ['EN_PROGRESO'], EN_PROGRESO: ['RESUELTO'], RESUELTO: ['CERRADO','EN_PROGRESO'], CERRADO: [] }[t.estado]
  return <div className="ticket-print"><header><div><p className="eyebrow">Ticket #{t.id_ticket}</p><h1>{t.titulo}</h1><p>{t.empresa_nombre} · {t.categoria_nombre}</p></div><div className="ticket-header-actions"><span className={`badge ${t.prioridad.toLowerCase()}`}>{t.prioridad}</span>{t.vencido && <span className="badge sla-overdue">SLA vencido</span>}{!t.vencido && t.sla_por_vencer && <span className="badge sla-warning">SLA por vencer</span>}<button className="secondary print-hide" onClick={() => window.print()}>Guardar / imprimir PDF</button></div></header>{error && <div className="alert error print-hide">{error}</div>}<TicketProgress state={t.estado} /><div className="detail-grid"><section className="panel"><h2>Detalle</h2><p>{t.descripcion}</p><dl><div><dt>Estado</dt><dd>{t.estado}</dd></div><div><dt>Técnico</dt><dd>{t.tecnico_nombre || 'Sin asignar'}</dd></div><div><dt>SLA</dt><dd>{t.horas_sla} horas</dd></div><div><dt>Vence</dt><dd>{t.fecha_vencimiento ? new Date(t.fecha_vencimiento).toLocaleString('es-CL', { dateStyle: 'medium', timeStyle: 'short' }) : '—'}</dd></div></dl>{supervisor && t.estado === 'ABIERTO' && <div className="actions print-hide"><Link className="button secondary" to={`/tickets/${id}/editar`}>Editar / asignar técnico</Link><button className="danger" onClick={removeTicket}>Eliminar ticket</button></div>}<div className="actions print-hide">{next.filter(state => state !== 'ASIGNADO' || t.tecnico_id).map(state => <button key={state} onClick={() => mutate('estado/', 'POST', { estado: state })}>Pasar a {state.replaceAll('_', ' ')}</button>)}</div></section><section className="panel"><h2>Comentarios</h2><div className="timeline">{t.comentarios.map(c => <article key={c.numero}><strong>{c.autor}</strong><small>{new Date(c.fecha).toLocaleString()}</small>{editing === c.numero ? <form className="print-hide" onSubmit={saveComment}><textarea minLength="2" maxLength="4000" required value={editText} onChange={e => setEditText(e.target.value)} /><div className="actions"><button>Guardar comentario</button><button className="secondary" type="button" onClick={() => setEditing(null)}>Cancelar</button></div></form> : <p>{c.texto}</p>}{supervisor && t.estado !== 'CERRADO' && editing !== c.numero && <div className="actions print-hide"><button className="link" onClick={() => { setEditing(c.numero); setEditText(c.texto) }}>Editar</button><button className="link danger" onClick={() => { if (confirm('¿Eliminar este comentario?')) mutate(`comentarios/${c.numero}/`, 'DELETE') }}>Eliminar</button></div>}</article>)}</div>{t.estado !== 'CERRADO' && <form className="print-hide" onSubmit={comment}><textarea minLength="2" maxLength="4000" required value={text} onChange={e => setText(e.target.value)} placeholder="Agregar comentario…" /><button>Comentar</button></form>}</section></div></div>
}

const masterConfig={empresas:{title:'Empresas',fields:[['rut','RUT'],['razon_social','Razón social'],['plan','Plan'],['activo','Activo']],defaults:{rut:'',razon_social:'',plan:'BASICO',activo:true}},categorias:{title:'Categorías',fields:[['nombre','Nombre'],['horas_sla','Horas SLA'],['activo','Activo']],defaults:{nombre:'',horas_sla:8,activo:true}},tecnicos:{title:'Técnicos',fields:[['rut','RUT'],['nombre','Nombre'],['email','Correo'],['activo','Activo']],defaults:{rut:'',nombre:'',email:'',activo:true}}}
function Masters({ type }) {
  const cfg = masterConfig[type]
  const idKey = `id_${type === 'categorias' ? 'categoria' : type === 'empresas' ? 'empresa' : 'tecnico'}`
  const [data, setData] = useState({ count: 0, next: null, results: [] })
  const [form, setForm] = useState(cfg.defaults)
  const [editing, setEditing] = useState(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => { setForm(cfg.defaults); setEditing(null); setSearch(''); setPage(1); setError(null) }, [type])
  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)
    const query = new URLSearchParams({ search, page, page_size: 10 })
    api(`/${type}/?${query}`).then(result => { if (active) setData(result) })
      .catch(err => { if (active) setError(err) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [type, search, page, reload])

  async function save(event) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api(editing ? `/${type}/${editing}/` : `/${type}/`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(form) })
      setForm(cfg.defaults)
      setEditing(null)
      setPage(1)
      setReload(value => value + 1)
    } catch (err) { setError(err) } finally { setSaving(false) }
  }

  function edit(row) {
    setEditing(row[idKey])
    setForm(Object.fromEntries(cfg.fields.map(([field]) => [field, row[field]])))
    setError(null)
  }

  async function remove(row) {
    if (!confirm('¿Eliminar este registro?')) return
    setError(null)
    try { await api(`/${type}/${row[idKey]}/`, { method: 'DELETE' }); setPage(1); setReload(value => value + 1) }
    catch (err) { setError(err) }
  }

  return <><header><div><p className="eyebrow">Mantenedor</p><h1>{cfg.title}</h1></div></header>
    <ErrorNotice error={error} />
    <div className="filters"><input type="search" aria-label={`Buscar ${cfg.title.toLowerCase()}`} placeholder={`Buscar ${cfg.title.toLowerCase()}…`} value={search} onChange={event => { setSearch(event.target.value); setPage(1) }} /></div>
    <div className="master-grid">
      <section className="panel" aria-busy={loading}>
        {loading ? <p className="center" role="status">Cargando registros…</p> : <div className="table-wrap"><table><thead><tr>{cfg.fields.map(([, label]) => <th key={label}>{label}</th>)}<th>Acciones</th></tr></thead><tbody>{data.results.map(row => <tr key={row[idKey]}>{cfg.fields.map(([field]) => <td key={field}>{typeof row[field] === 'boolean' ? (row[field] ? 'Sí' : 'No') : row[field]}</td>)}<td><button className="link" onClick={() => edit(row)}>Editar</button> <button className="link danger" onClick={() => remove(row)}>Eliminar</button></td></tr>)}</tbody></table>{!data.results.length && <p className="empty">No hay registros.</p>}</div>}
        {!error && !loading && <Pagination page={page} count={data.count} next={data.next} onPage={setPage} label={cfg.title.toLowerCase()} />}
      </section>
      <section className="panel form-panel"><h2>{editing ? 'Editar' : 'Nuevo registro'}</h2>
        <form onSubmit={save}>{cfg.fields.map(([field, label]) => field === 'activo'
          ? <label className="check" key={field}><input type="checkbox" checked={form[field]} onChange={event => setForm({ ...form, [field]: event.target.checked })} />{label}</label>
          : field === 'plan'
            ? <label key={field}>{label}<select value={form[field]} onChange={event => setForm({ ...form, [field]: event.target.value })}><option>BASICO</option><option>PREMIUM</option></select></label>
            : <label key={field}>{label}<input required type={field === 'horas_sla' ? 'number' : field === 'email' ? 'email' : 'text'} min={field === 'horas_sla' ? 1 : undefined} max={field === 'horas_sla' ? 8760 : undefined} value={form[field]} onChange={event => setForm({ ...form, [field]: field === 'horas_sla' ? +event.target.value : event.target.value })} /></label>)}
          <div className="actions"><button disabled={saving}>{saving ? 'Guardando…' : editing ? 'Guardar cambios' : 'Crear'}</button>{editing && <button type="button" className="secondary" onClick={() => { setEditing(null); setForm(cfg.defaults); setError(null) }}>Cancelar</button>}</div>
        </form>
      </section>
    </div>
  </>
}

function Report() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    api('/reportes/soporte/').then(setData).catch(err => setError(err.message))
  }, [])
  if (error) return <div role="alert" className="alert error">{error}</div>
  if (!data) return <div className="center">Calculando reporte…</div>

  const overdue = data.tickets_vencidos.map(ticket => ({ ...ticket, empresa_nombre: ticket.empresa, vencido: true }))
  return <>
    <header><h1>Reporte SLA</h1></header>
    <div className="detail-grid">
      <section className="panel">
        <h2>Tickets vencidos</h2>
        <TicketTable rows={overdue} />
      </section>
      <section className="panel">
        <h2>Promedio de resolución por técnico</h2>
        {data.promedio_resolucion_por_tecnico.length === 0 && <p className="empty">Aún no hay tickets cerrados.</p>}
        {data.promedio_resolucion_por_tecnico.map(row => <div className="metric-row" key={row.id_tecnico}>
          <span>{row.tecnico}</span><strong>{row.horas_promedio} h</strong>
        </div>)}
      </section>
    </div>
  </>
}

function History() {
  const [data, setData] = useState({ count: 0, results: [] })
  const [filters, setFilters] = useState({ search: '', accion: '', entidad: '', registro: '', desde: '', hasta: '' })
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [reload, setReload] = useState(0)
  const actions = {
    CREAR: 'Crear', MODIFICAR: 'Modificar', ELIMINAR: 'Eliminar', CAMBIAR_ESTADO: 'Cambiar estado',
    CAMBIAR_PERMISOS: 'Cambiar permisos', LOGIN: 'Iniciar sesión', LOGOUT: 'Cerrar sesión',
    LOGIN_FALLIDO: 'Intento de acceso fallido', ACCESO_RECHAZADO: 'Acceso rechazado',
    SOLICITUD_FALLIDA: 'Solicitud fallida', SESION_VENCIDA: 'Sesión vencida por inactividad',
  }
  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    const query = new URLSearchParams({ page, page_size: 20 })
    Object.entries(filters).forEach(([key, value]) => { if (value) query.set(key, value) })
    api(`/historial/?${query}`).then(result => { if (active) setData(result) })
      .catch(err => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [filters, page, reload])

  function changeFilter(field, value) {
    setFilters(current => ({ ...current, [field]: value }))
    setPage(1)
    setSelected(null)
  }

  return <>
    <header><h1>Historial de acciones</h1><button className="secondary" onClick={() => setReload(value => value + 1)}>Actualizar</button></header>
    <section className="panel">
      <h2>Buscar acciones</h2>
      <div className="history-filters">
        <label>Usuario o recurso<input type="search" value={filters.search} onChange={event => changeFilter('search', event.target.value)} /></label>
        <label>Acción<select value={filters.accion} onChange={event => changeFilter('accion', event.target.value)}>
          <option value="">Todas</option>{Object.entries(actions).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
        </select></label>
        <label>Recurso<select value={filters.entidad} onChange={event => changeFilter('entidad', event.target.value)}>
          <option value="">Todos</option>{['ticket', 'comentario', 'empresa', 'categoria', 'tecnico', 'usuario', 'grupo'].map(value => <option key={value} value={value}>{value}</option>)}
        </select></label>
        <label>ID del registro<input value={filters.registro} onChange={event => changeFilter('registro', event.target.value)} /></label>
        <label>Desde<input type="date" value={filters.desde} onChange={event => changeFilter('desde', event.target.value)} /></label>
        <label>Hasta<input type="date" value={filters.hasta} onChange={event => changeFilter('hasta', event.target.value)} /></label>
      </div>
    </section>
    {error && <div role="alert" className="alert error">{error}</div>}
    <section className="panel" aria-busy={loading}>
      <h2>Acciones registradas</h2>
      {loading ? <p className="center" role="status">Cargando historial…</p> : <div className="table-wrap">
        <table><thead><tr><th>Fecha</th><th>Usuario</th><th>Acción</th><th>Recurso</th><th>Resultado</th><th>Detalle</th></tr></thead>
          <tbody>{data.results.map(event => <tr key={event.id}>
            <td>{new Date(event.fecha).toLocaleString('es-CL')}</td>
            <td>{event.usuario}</td><td>{actions[event.accion] || event.accion}</td>
            <td>{event.entidad} {event.registro && `#${event.registro}`}</td>
            <td>{event.resultado} · {event.codigo_http}</td>
            <td><button className="link" onClick={() => setSelected(event)}>Ver #{event.id}</button></td>
          </tr>)}</tbody>
        </table>
        {!data.results.length && <p className="empty">No hay acciones para estos filtros.</p>}
      </div>}
      <div className="actions history-pagination">
        <button className="secondary" disabled={loading || page === 1} onClick={() => setPage(value => value - 1)}>Anterior</button>
        <span>Página {page} · {data.count} acciones</span>
        <button className="secondary" disabled={loading || !data.next} onClick={() => setPage(value => value + 1)}>Siguiente</button>
      </div>
    </section>
    {selected && <section className="panel history-detail">
      <h2>Acción #{selected.id}</h2>
      <dl>
        <div><dt>Usuario y rol</dt><dd>{selected.usuario} · {selected.rol}</dd></div>
        <div><dt>Origen e IP</dt><dd>{selected.origen} · {selected.ip || 'Sin identificar'}</dd></div>
        <div><dt>Solicitud</dt><dd>{selected.solicitud}</dd></div>
        <div><dt>Ruta</dt><dd>{selected.metodo} {selected.ruta}</dd></div>
      </dl>
      <p>Campos afectados · {selected.campos.join(', ') || 'Sin cambios de campos'}</p>
      <div className="grid two">
        <div><h3>Valores anteriores</h3><pre>{JSON.stringify(selected.anterior, null, 2)}</pre></div>
        <div><h3>Valores nuevos</h3><pre>{JSON.stringify(selected.nuevo, null, 2)}</pre></div>
      </div>
      <button className="secondary" onClick={() => setSelected(null)}>Cerrar detalle</button>
    </section>}
  </>
}

function AppRoutes() {
  return <Routes>
    <Route path="/login" element={<Login />} />
    <Route path="*" element={<Protected><Layout><Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/tickets" element={<Tickets />} />
      <Route path="/tickets/:id" element={<TicketDetail />} />
      <Route element={<SupervisorRoutes />}>
        <Route path="/tickets/nuevo" element={<TicketForm />} />
        <Route path="/tickets/:id/editar" element={<TicketForm />} />
        <Route path="/empresas" element={<Masters type="empresas" />} />
        <Route path="/categorias" element={<Masters type="categorias" />} />
        <Route path="/tecnicos" element={<Masters type="tecnicos" />} />
        <Route path="/reporte" element={<Report />} />
        <Route path="/historial" element={<History />} />
      </Route>
    </Routes></Layout></Protected>} />
  </Routes>
}
export default function App(){return <AuthProvider><AppRoutes/></AuthProvider>}

