import React, { useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowDownRight, ArrowRight, CalendarDays, Check, ChevronDown, Clock3, Filter, Heart, MapPin, Minus, Plus, Search, Sparkles, Ticket, X } from 'lucide-react'
import './style.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api'
const covers = {
  concert: 'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?auto=format&fit=crop&w=1000&q=85',
  conference: 'https://images.unsplash.com/photo-1475721027785-f74eccf877e2?auto=format&fit=crop&w=1000&q=85',
  sports: 'https://images.unsplash.com/photo-1461896836934-ffe607ba8211?auto=format&fit=crop&w=1000&q=85',
  theatre: 'https://images.unsplash.com/photo-1503095396549-807759245b35?auto=format&fit=crop&w=1000&q=85',
  default: 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=1000&q=85'
}
const imgFor = e => e.image_url || covers[e.category?.toLowerCase()] || covers.default
const fmtDate = value => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
const fmtTime = value => new Date(value).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })

async function api(path, { token, ...options } = {}) {
  const response = await fetch(`${API}${path}`, { ...options, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options?.headers } })
  const data = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) throw new Error(data?.detail || 'Something went wrong. Please try again.')
  return data
}

function App() {
  const [events, setEvents] = useState([]), [session, setSession] = useState(() => JSON.parse(localStorage.getItem('eventide-session') || 'null'))
  const [query, setQuery] = useState(''), [category, setCategory] = useState(''), [minPrice, setMinPrice] = useState(''), [maxPrice, setMaxPrice] = useState(''), [dateFrom, setDateFrom] = useState(''), [dateTo, setDateTo] = useState('')
  const [page, setPage] = useState('discover'), [authOpen, setAuthOpen] = useState(false), [authMode, setAuthMode] = useState('login'), [selected, setSelected] = useState(null)
  const [bookings, setBookings] = useState([]), [notice, setNotice] = useState(''), [busy, setBusy] = useState(false), [editing, setEditing] = useState(null), [adminOpen, setAdminOpen] = useState(false)
  const [liked, setLiked] = useState([])
  const isAdmin = session?.user?.role === 'admin'

  async function loadEvents() {
    try {
      const params = new URLSearchParams()
      if (query) params.set('q', query)
      if (category) params.set('category', category)
      if (minPrice) params.set('min_price', minPrice)
      if (maxPrice) params.set('max_price', maxPrice)
      if (dateFrom) params.set('date_from', new Date(`${dateFrom}T00:00:00`).toISOString())
      if (dateTo) params.set('date_to', new Date(`${dateTo}T23:59:59`).toISOString())
      setEvents(await api(`/events/search?${params}`))
    } catch (e) { setNotice(e.message) }
  }
  async function loadBookings() { if (session) try { setBookings(await api('/bookings/me', { token: session.access_token })) } catch (e) { setNotice(e.message) } }
  useEffect(() => { loadEvents() }, [query, category, minPrice, maxPrice, dateFrom, dateTo])
  useEffect(() => { loadBookings() }, [session])
  useEffect(() => { if (notice) { const t = setTimeout(() => setNotice(''), 4200); return () => clearTimeout(t) } }, [notice])
  const featured = useMemo(() => events[0], [events])

  async function submitAuth(form) {
    setBusy(true)
    try {
      const data = await api(`/auth/${authMode === 'login' ? 'login' : 'register'}`, { method: 'POST', body: JSON.stringify(form) })
      const next = { access_token: data.access_token, user: data.user }
      localStorage.setItem('eventide-session', JSON.stringify(next)); setSession(next); setAuthOpen(false); setNotice(`Welcome${data.user.name ? `, ${data.user.name.split(' ')[0]}` : ''}!`)
    } catch (e) { setNotice(e.message) } finally { setBusy(false) }
  }
  async function book(event, count) {
    if (!session) { setAuthMode('login'); setAuthOpen(true); return }
    setBusy(true)
    try { await api(`/events/${event.id}/book`, { method: 'POST', token: session.access_token, body: JSON.stringify({ tickets: count }) }); setSelected(null); setNotice('Your tickets are confirmed. See you there!'); await loadEvents(); await loadBookings() }
    catch (e) { setNotice(e.message) } finally { setBusy(false) }
  }
  async function cancel(booking) {
    try { await api(`/bookings/${booking.id}/cancel`, { method: 'POST', token: session.access_token }); setNotice('Booking cancelled and seats returned.'); await loadBookings(); await loadEvents() }
    catch (e) { setNotice(e.message) }
  }
  async function deleteEvent(event) {
    if (!confirm(`Delete ${event.name}?`)) return
    try { await api(`/events/${event.id}`, { method: 'DELETE', token: session.access_token }); setNotice('Event removed.'); loadEvents() } catch (e) { setNotice(e.message) }
  }
  async function addSeats(event) {
    const seats = Number(prompt(`How many seats would you like to add to ${event.name}?`))
    if (!Number.isInteger(seats) || seats < 1) return
    try { await api(`/events/${event.id}/add-seats`, { method: 'POST', token: session.access_token, body: JSON.stringify({ seats }) }); setNotice(`${seats} seats added.`); loadEvents() } catch (e) { setNotice(e.message) }
  }

  return <div className="app-shell">
    <div className="topline"><span><Sparkles size={13}/> YOUR CITY, YOUR NEXT STORY</span><span className="topline-right">Thoughtfully picked. Made for memories.</span></div>
    <header className="nav wrap">
      <a className="brand" href="#top" onClick={() => setPage('discover')}><span className="brand-mark">e</span><span>eventide<span className="brand-dot">.</span></span></a>
      <nav className="nav-links"><button className={page === 'discover' ? 'nav-active' : ''} onClick={() => setPage('discover')}>Discover</button><button className={page === 'bookings' ? 'nav-active' : ''} onClick={() => session ? setPage('bookings') : setAuthOpen(true)}>My tickets</button>{isAdmin && <button onClick={() => setAdminOpen(true)}>Manage events</button>}</nav>
      <div className="nav-end">{session ? <><span className="user-chip"><span className="avatar">{session.user.name?.[0] || 'E'}</span>{session.user.name?.split(' ')[0]}</span><button className="signout" onClick={() => { localStorage.removeItem('eventide-session'); setSession(null); setPage('discover') }}>Sign out</button></> : <button className="btn btn-dark btn-small" onClick={() => { setAuthMode('login'); setAuthOpen(true) }}>Sign in <ArrowRight size={14}/></button>}</div>
    </header>

    {page === 'discover' ? <main id="top">
      <section className="hero wrap"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line"/> THE GOOD STUFF IS OUT THERE</div><h1>Make room for<br/><em>something</em> memorable.</h1><p>Little plans make the best stories. Find the concerts, conversations and nights out worth showing up for.</p><a href="#events" className="hero-link">Explore what's on <span><ArrowDownRight size={17}/></span></a><div className="hero-count"><span className="count-avatars"><i>J</i><i>M</i><i>S</i><i>+</i></span><span><b>Good company</b><br/>starts with great plans</span></div></div>
        <div className="hero-art"><div className="hero-image" style={{ backgroundImage: `url('${featured ? imgFor(featured) : covers.default}')` }}><span className="hero-image-label"><span className="live-dot"/> WHAT'S HAPPENING NEXT</span></div><div className="hero-stamp"><span>FIND YOUR</span><strong>moment</strong><span>IN THE CITY</span></div><div className="hero-note"><span className="note-star">✳</span><span>One good night<br/>can stay with you.</span></div></div>
      </section>
      <section className="discovery wrap" id="events"><div className="section-heading"><div><div className="eyebrow"><span className="eyebrow-line"/> THE CITY IS CALLING</div><h2>Plans worth <em>making.</em></h2></div><span className="results-count">{events.length} moments to discover <ArrowDownRight size={15}/></span></div>
        <div className="searchbar"><div className="search-input"><Search size={18}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="An artist, a place, a feeling..." aria-label="Search events"/>{query && <button onClick={() => setQuery('')}><X size={15}/></button>}</div><div className="filters"><Filter size={16}/><select value={category} onChange={e => setCategory(e.target.value)} aria-label="Filter category"><option value="">All events</option>{['concert','conference','sports','theatre'].map(x => <option key={x} value={x}>{x[0].toUpperCase()+x.slice(1)}</option>)}</select><div className="price-filter"><span>$</span><input type="number" min="0" placeholder="From" value={minPrice} onChange={e => setMinPrice(e.target.value)}/><span className="price-divider">–</span><input type="number" min="0" placeholder="To" value={maxPrice} onChange={e => setMaxPrice(e.target.value)}/></div><div className="date-filter"><input type="date" aria-label="Events from date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)}/><span>to</span><input type="date" aria-label="Events through date" value={dateTo} onChange={e=>setDateTo(e.target.value)}/></div></div></div>
        <div className="event-grid">{events.map((event, idx) => <article className={`event-card ${idx === 0 ? 'event-featured' : ''}`} key={event.id}><div className="event-photo" style={{ backgroundImage: `url('${imgFor(event)}')` }}><span className="category-tag">{event.category}</span><button className={`heart-btn ${liked.includes(event.id) ? 'is-liked' : ''}`} onClick={() => setLiked(liked.includes(event.id) ? liked.filter(x => x !== event.id) : [...liked, event.id])} aria-label="Save event"><Heart size={17} fill={liked.includes(event.id) ? 'currentColor' : 'none'}/></button><div className="photo-date"><b>{new Date(event.starts_at).toLocaleDateString('en-US', {day:'2-digit'})}</b><span>{new Date(event.starts_at).toLocaleDateString('en-US', {month:'short'}).toUpperCase()}</span></div></div><div className="event-content"><div className="event-meta"><span><CalendarDays size={14}/>{fmtDate(event.starts_at)}</span><span><Clock3 size={14}/>{fmtTime(event.starts_at)}</span></div><h3>{event.name}</h3><p className="event-venue"><MapPin size={15}/>{event.venue}</p><p className="event-description">{event.description || `A lovely ${event.category} experience, right here in the city.`}</p><div className="event-foot"><div className="event-price"><b>${Number(event.price).toFixed(0)}</b><span> / person</span></div><button className="book-btn" disabled={event.seats_available < 1 || new Date(event.starts_at) <= new Date()} onClick={() => setSelected(event)}>{event.seats_available < 1 ? 'Sold out' : 'Get tickets'} <ArrowRight size={15}/></button></div><div className="availability">{event.seats_available < 1 ? 'All tickets claimed' : `${event.seats_available} spots left`}<span className="stock"><i style={{width:`${Math.min(100, Math.max(8, event.seats_available/Math.max(event.seats_available+6, 12)*100))}%`}}/></span></div>{isAdmin && <div className="admin-row"><button onClick={() => {setEditing(event);setAdminOpen(true)}}>Edit</button><button onClick={() => addSeats(event)}>+ Seats</button><button onClick={() => deleteEvent(event)}>Delete</button></div>}</div></article>)}</div>
        {events.length === 0 && <div className="empty-state"><span>✳</span><h3>No plans found (yet).</h3><p>Try a different search. Something good is always around the corner.</p><button className="btn btn-dark" onClick={() => {setQuery('');setCategory('');setMinPrice('');setMaxPrice('');setDateFrom('');setDateTo('')}}>Clear filters <ArrowRight size={15}/></button></div>}
      </section>
      <section className="closing-banner wrap"><div className="closing-spark">✳</div><div><span className="eyebrow">A LITTLE NUDGE</span><h2>Say yes to <em>going out.</em></h2><p>You'll remember the nights you didn't stay in.</p></div><a href="#events" className="round-arrow"><ArrowDownRight size={20}/></a></section>
    </main> : <section className="bookings-page wrap"><div className="eyebrow"><span className="eyebrow-line"/> YOUR LITTLE BLACK BOOK</div><h1>Your <em>tickets.</em></h1><p className="page-intro">All your good plans, gathered in one place.</p>{bookings.length ? <div className="booking-list">{bookings.map(b => <article className="booking-card" key={b.id}><div className="booking-icon"><Ticket size={22}/></div><div className="booking-main"><span className={`status status-${b.status}`}>{b.status}</span><h3>{b.event_name}</h3><p><MapPin size={14}/>{b.venue} <span>·</span> {fmtDate(b.starts_at)}</p></div><div className="booking-details"><span>{b.tickets} {b.tickets === 1 ? 'ticket' : 'tickets'}</span><b>${Number(b.total_price).toFixed(2)}</b></div>{b.status === 'confirmed' && new Date(b.starts_at) > new Date() && <button className="cancel-btn" onClick={() => cancel(b)}>Cancel booking</button>}</article>)}</div> : <div className="empty-state"><span>✳</span><h3>No tickets just yet.</h3><p>Your next favorite memory is one good plan away.</p><button className="btn btn-dark" onClick={() => setPage('discover')}>Find your moment <ArrowRight size={15}/></button></div>}</section>}
    <footer className="footer wrap"><a className="brand" href="#top"><span className="brand-mark">e</span><span>eventide<span className="brand-dot">.</span></span></a><span>Made for the moments that matter.</span><span>© {new Date().getFullYear()} Eventide</span></footer>

    {notice && <div className="toast"><span><Check size={15}/></span>{notice}<button onClick={() => setNotice('')}><X size={14}/></button></div>}
    {authOpen && <AuthModal mode={authMode} setMode={setAuthMode} close={() => setAuthOpen(false)} submit={submitAuth} busy={busy}/>}
    {selected && <TicketModal event={selected} close={() => setSelected(null)} book={book} busy={busy}/>}
    {adminOpen && <AdminModal close={() => {setAdminOpen(false);setEditing(null)}} event={editing} token={session?.access_token} done={async msg => {setAdminOpen(false);setEditing(null);setNotice(msg);await loadEvents()}}/>}
  </div>
}

function AuthModal({ mode, setMode, close, submit, busy }) {
  const [error, setError] = useState('')
  async function onSubmit(e) { e.preventDefault(); const f = new FormData(e.currentTarget); try { await submit({ ...(mode === 'register' ? { name:f.get('name') } : {}), email:f.get('email'), password:f.get('password') }) } catch (err) { setError(err.message) } }
  return <div className="overlay" onClick={close}><div className="modal auth-modal" onClick={e => e.stopPropagation()}><button className="modal-close" onClick={close}><X size={19}/></button><div className="modal-symbol">e<span>.</span></div><div className="eyebrow">YOUR NEXT STORY STARTS HERE</div><h2>{mode === 'login' ? 'Welcome back.' : 'Come on in.'}</h2><p>{mode === 'login' ? 'Your good plans are waiting.' : 'A little account for all your big plans.'}</p><form onSubmit={onSubmit}>{mode === 'register' && <label>Your name<input name="name" required minLength="2" placeholder="Alex Morgan"/></label>}<label>Email address<input name="email" type="email" required placeholder="you@example.com"/></label><label>Password<input name="password" type="password" required minLength="8" placeholder="At least 8 characters"/></label>{error && <div className="form-error">{error}</div>}<button className="btn btn-dark submit-btn" disabled={busy}>{busy ? 'One moment…' : mode === 'login' ? 'Sign in' : 'Create account'} <ArrowRight size={16}/></button></form><p className="switch-auth">{mode === 'login' ? 'New around here?' : 'Already have an account?'} <button onClick={() => {setMode(mode === 'login' ? 'register' : 'login');setError('')}}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button></p><small>By continuing, you agree to show up and have a good time.</small></div></div>
}

function TicketModal({ event, close, book, busy }) {
  const [count, setCount] = useState(1)
  return <div className="overlay" onClick={close}><div className="modal ticket-modal" onClick={e => e.stopPropagation()}><button className="modal-close" onClick={close}><X size={19}/></button><div className="ticket-modal-image" style={{backgroundImage:`url('${imgFor(event)}')`}}/><div className="ticket-modal-copy"><span className="category-tag">{event.category}</span><h2>{event.name}</h2><p><CalendarDays size={15}/>{fmtDate(event.starts_at)} at {fmtTime(event.starts_at)}</p><p><MapPin size={15}/>{event.venue}</p><div className="ticket-select"><span>How many tickets?</span><div className="counter"><button disabled={count <= 1} onClick={() => setCount(count-1)}><Minus size={15}/></button><b>{count}</b><button disabled={count >= event.seats_available} onClick={() => setCount(count+1)}><Plus size={15}/></button></div></div><div className="total-line"><span>Total</span><b>${(count * Number(event.price)).toFixed(2)}</b></div><button className="btn btn-dark submit-btn" disabled={busy} onClick={() => book(event, count)}>{busy ? 'Reserving…' : 'Confirm tickets'} <ArrowRight size={16}/></button><small>Free cancellation before the event begins.</small></div></div></div>
}

function AdminModal({ close, event, token, done }) {
  const [busy,setBusy] = useState(false), [error,setError] = useState('')
  const localDate = event ? new Date(event.starts_at).toISOString().slice(0,16) : ''
  async function save(e) { e.preventDefault(); setBusy(true); const f = new FormData(e.currentTarget); const body = {code:f.get('code'),name:f.get('name'),venue:f.get('venue'),category:f.get('category'),starts_at:new Date(f.get('starts_at')).toISOString(),price:Number(f.get('price')),seats_available:Number(f.get('seats_available')),description:f.get('description'),image_url:f.get('image_url')}; try { await api(event ? `/events/${event.id}` : '/events',{method:event?'PUT':'POST',token,body:JSON.stringify(body)}); await done(event?'Event updated.':'Event created.')} catch(err){setError(err.message)} finally{setBusy(false)} }
  return <div className="overlay" onClick={close}><div className="modal admin-modal" onClick={e=>e.stopPropagation()}><button className="modal-close" onClick={close}><X size={19}/></button><div className="eyebrow">THE HOST'S DESK</div><h2>{event ? 'Edit the details.' : 'Add a little magic.'}</h2><p>Give people something lovely to look forward to.</p><form onSubmit={save} className="admin-form"><label>Event name<input name="name" defaultValue={event?.name} required minLength="2"/></label><div className="form-row"><label>Event code<input name="code" defaultValue={event?.code} required/></label><label>Category<select name="category" defaultValue={event?.category||'concert'}>{['concert','conference','sports','theatre'].map(x=><option key={x}>{x}</option>)}</select></label></div><label>Venue<input name="venue" defaultValue={event?.venue} required/></label><div className="form-row"><label>Date & time<input name="starts_at" type="datetime-local" defaultValue={localDate} required/></label><label>Price ($)<input name="price" type="number" min="0" step="0.01" defaultValue={event?.price} required/></label></div><div className="form-row"><label>Available seats<input name="seats_available" type="number" min="0" defaultValue={event?.seats_available ?? 20} required/></label><label>Cover image URL<input name="image_url" type="url" defaultValue={event?.image_url}/></label></div><label>A few words<input name="description" defaultValue={event?.description} placeholder="What makes this one special?"/></label>{error&&<div className="form-error">{error}</div>}<button className="btn btn-dark submit-btn" disabled={busy}>{busy?'Saving…':event?'Save changes':'Create event'} <ArrowRight size={16}/></button></form></div></div>
}

createRoot(document.getElementById('root')).render(<App />)
