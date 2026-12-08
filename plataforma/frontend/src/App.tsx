import { useEffect, useRef, useState, type ChangeEvent, type ReactNode } from 'react'
import { BookOpen, Camera, Check, CheckCheck, ChevronRight, CircleHelp, FileText, History, ImagePlus, Layers3, Lightbulb, LoaderCircle, Menu, MessageCircle, Pencil, Plus, RefreshCw, RotateCcw, Send, Settings2, ShieldCheck, Sparkles, Trash2, Upload, Users, X } from 'lucide-react'
import { api, type Atlas, type Health, type HistoryItem, type Session } from './api'

type Example = { lines: string[]; image: string; description: string; line_sources: string[]; dataset_url: string }

type View = 'notebook' | 'history' | 'atlas'
const steps = ['Seu caderno', 'Conferir leitura', 'Revisar o caminho', 'Nova tentativa']
const time = (s: string) => new Date(s).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

function Card({ children, className = '' }: { children: ReactNode; className?: string }) { return <section className={'card ' + className}>{children}</section> }
function Busy({ children }: { children: ReactNode }) { return <span className="busy"><LoaderCircle size={17} className="spin" />{children}</span> }

export default function App() {
  const [view, setView] = useState<View>('notebook')
  const [phase, setPhase] = useState(0)
  const [lines, setLines] = useState<string[]>(['', ''])
  const [session, setSession] = useState<Session | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [image, setImage] = useState<string | null>(null)
  const [source, setSource] = useState('manual')
  const [sample, setSample] = useState<Example | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)
  const [consent, setConsent] = useState(false)
  const [question, setQuestion] = useState('')
  const [retry, setRetry] = useState('')
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [atlas, setAtlas] = useState<Atlas | null>(null)
  const [modal, setModal] = useState<'connection' | 'help' | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const input = useRef<HTMLInputElement>(null)

  async function refreshHealth() { try { setHealth(await api<Health>('/health')) } catch { setHealth(null) } }
  useEffect(() => { void refreshHealth(); const timer = setInterval(() => void refreshHealth(), 30000); return () => clearInterval(timer) }, [])
  useEffect(() => { if (view === 'history') void api<HistoryItem[]>('/sessions').then(setHistory).catch(e => setError(e.message)); if (view === 'atlas') void api<Atlas>('/atlas').then(setAtlas).catch(e => setError(e.message)) }, [view])
  useEffect(() => () => { if (image?.startsWith('blob:')) URL.revokeObjectURL(image) }, [image])
  useEffect(() => {
    if (!modal) return
    const close = (e: KeyboardEvent) => { if (e.key === 'Escape') setModal(null) }
    document.addEventListener('keydown', close)
    const before = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', close); document.body.style.overflow = before }
  }, [modal])

  async function work(name: string, action: () => Promise<void>) {
    if (busy) return
    setError(''); setBusy(name)
    try { await action() } catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível concluir. Tente novamente.') } finally { setBusy('') }
  }
  function reset() { setSession(null); setPhase(0); setImage(null); setFile(null); setLines(['', '']); setRetry(''); setQuestion(''); setSource('manual'); setSample(null); setConsent(false); setError(''); setView('notebook'); setMenuOpen(false) }
  function navigate(next: View) { setView(next); setError(''); setMenuOpen(false) }
  function selectFile(selected?: File) {
    if (!selected) return
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(selected.type)) { setError('Escolha uma foto JPG, PNG ou WebP.'); return }
    if (selected.size > 8 * 1024 * 1024) { setError('A imagem deve ter até 8 MB.'); return }
    setSample(null); setFile(selected); setImage(URL.createObjectURL(selected)); setSource('ai'); setError('')
  }
  async function example() { await work('example', async () => { const data = await api<Example>('/example'); setSample(data); setLines(data.lines); setImage(data.image); setFile(null); setSource('scratchmath'); setPhase(1) }) }
  async function transcribe() {
    if (!file) return
    await work('transcribe', async () => { const form = new FormData(); form.append('file', file); const data = await api<{ lines: string[] }>('/transcribe', 'POST', form); setLines(data.lines.length > 1 ? data.lines : [...data.lines, '']); setSource('ai'); setPhase(1) })
  }
  async function confirm() {
    await work('confirm', async () => { const data = await api<Session>('/sessions', 'POST', { lines: lines.map(s => s.trim()).filter(Boolean), consent, source }); setSession(data); setRetry(data.lines.join('\n')); setPhase(2); localStorage.setItem('mathtrace-last-session', data.id) })
  }
  async function hint() {
    if (!session) return
    await work('hint', async () => { const data = await api<Session>(`/sessions/${session.id}/hints`, 'POST', { question }); setSession(data); setQuestion('') })
  }
  async function attempt() {
    if (!session) return
    await work('attempt', async () => { const data = await api<Session>(`/sessions/${session.id}/attempts`, 'POST', { lines: retry.split('\n').map(s => s.trim()).filter(Boolean) }); setSession(data); setLines(data.lines); setPhase(data.analysis.status === 'solved' ? 3 : 2) })
  }
  async function resume(id: string) {
    await work('resume', async () => { const data = await api<Session>(`/sessions/${id}`); setSession(data); setLines(data.lines); setRetry(data.lines.join('\n')); setConsent(data.consent); setSource(data.source); setImage(null); setFile(null); setView('notebook'); setPhase(data.analysis.status === 'solved' ? 3 : 2) })
  }
  async function toggleConsent(value: boolean) {
    setConsent(value)
    if (session) await work('consent', async () => { const data = await api<Session>(`/sessions/${session.id}/consent`, 'PATCH', { consent: value }); setSession(data) })
  }
  async function requestHelp() {
    if (!session) return
    await work('help', async () => setSession(await api<Session>(`/sessions/${session.id}/help`, 'POST')))
  }
  const analysis = session?.analysis
  const resolved = analysis?.status === 'solved'
  const needsReview = analysis?.status === 'needs_review' || analysis?.status === 'original_changed'
  const currentHints = session?.hints.filter(h => h.attempt === session.attempts.length) ?? []
  const localConnected = health?.hint_ready

  return <div className="app-shell">
    <aside className={'sidebar ' + (menuOpen ? 'open' : '')}>
      <button className="brand" onClick={reset} aria-label="Math Trace, início"><img src="/math-trace-logo.jpg" alt="Math Trace" /></button>
      <div className="workspace-tag"><span className="workspace-avatar">A</span><div>Meu espaço de estudo<small>Matemática, com autonomia</small></div></div>
      <p className="nav-label">APRENDER</p>
      <nav aria-label="Navegação principal">
        <button className={view === 'notebook' ? 'nav-item active' : 'nav-item'} onClick={() => navigate('notebook')}><BookOpen size={19} />Meu caderno<span className="nav-active-dot" /></button>
        <button className={view === 'history' ? 'nav-item active' : 'nav-item'} onClick={() => navigate('history')}><History size={19} />Minhas tentativas</button>
        <button className={view === 'atlas' ? 'nav-item active' : 'nav-item'} onClick={() => navigate('atlas')}><Layers3 size={19} />Mapa da turma</button>
      </nav>
      <div className="sidebar-note"><span className="note-spark">✧</span><p>O próximo passo<br />começa com uma<br /><strong>boa pergunta.</strong></p><div className="note-decoration">x <span>+</span> y</div></div>
      <div className="sidebar-bottom"><button onClick={() => setModal('help')}><CircleHelp size={17} />Como funciona</button><button onClick={() => setModal('connection')}><Settings2 size={17} />Conexão dos modelos</button><div className="local-status"><span className={localConnected ? 'status-dot' : 'status-dot offline'} />{localConnected ? 'IA local conectada' : 'Conferir conexão da IA'}<small>Protótipo neste dispositivo</small></div></div>
    </aside>

    <div className="main-shell">
      <header className="topbar"><div className="breadcrumb"><button className="mobile-menu icon-button" onClick={() => setMenuOpen(!menuOpen)} aria-label="Abrir navegação"><Menu size={21} /></button><span>Math Trace</span><ChevronRight size={13} /><strong>{view === 'notebook' ? 'Meu caderno' : view === 'history' ? 'Minhas tentativas' : 'Mapa da turma'}</strong></div><div className="topbar-right"><span className="topbar-subject"><span className="tiny-square" />Matemática</span><div className="avatar" aria-label="Estudante">A</div></div></header>
      <main>
        {error && <div className="error-banner" role="alert"><CircleHelp size={18} /><span>{error}</span><button className="icon-button" onClick={() => setError('')} aria-label="Fechar aviso"><X size={16} /></button></div>}
        {view === 'notebook' && <>
          <div className="page-heading"><div><p className="eyebrow">SEU RACIOCÍNIO TEM VALOR</p><h1>{resolved ? 'Você construiu a sua resposta.' : 'Vamos olhar para o seu caminho.'}</h1><p className="page-description">Um passo de cada vez. Use as pistas para revisar, tentar e descobrir.</p></div><button className="button secondary new-button" onClick={reset} disabled={!!busy}><Plus size={17} />Nova resolução</button></div>
          <div className="stepper" aria-label="Etapas da resolução">{steps.map((name, i) => <div key={name} className={'step ' + (i === phase ? 'current' : i < phase ? 'complete' : '')}><span className="step-number">{i < phase ? <Check size={14} /> : i + 1}</span><span>{name}</span>{i < 3 && <div className="step-line" />}</div>)}</div>

          <div className="workspace-grid">
            <div className="workspace-main">
              {phase === 0 ? <Card className="upload-card">
                <div className="card-heading"><div className="section-title"><Camera size={20} /><h2>Seu caderno, do seu jeito</h2></div><span className="pill">Equações do 1º grau</span></div>
                <p className="card-intro">Fotografe o enunciado e os passos que você já fez. Não precisa estar tudo certo.</p>
                <input ref={input} type="file" accept="image/png,image/jpeg,image/webp" className="visually-hidden" aria-label="Selecionar foto da resolução" onChange={(e: ChangeEvent<HTMLInputElement>) => selectFile(e.target.files?.[0])} />
                <div className={'dropzone ' + (drag ? 'dragging ' : '') + (image ? 'has-image' : '')} onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={e => { e.preventDefault(); setDrag(false); selectFile(e.dataTransfer.files[0]) }}>
                  {image ? <><img src={image} alt="Foto da sua resolução" /><button className="button secondary small replace-photo" onClick={() => input.current?.click()}><RefreshCw size={14} />Trocar foto</button></> : <><div className="upload-illustration"><div className="paper-mini"><span>ax + b = c</span><span>Seu caminho…</span><span className="paper-question">?</span></div><div className="camera-badge"><Camera size={21} /></div></div><h3>Traga sua resolução para cá</h3><p>Arraste uma foto ou escolha um arquivo do seu dispositivo.</p><button className="button primary" onClick={() => input.current?.click()}><Upload size={17} />Escolher foto</button><span className="file-types">JPG, PNG ou WebP · até 8 MB</span></>}
                </div>
                {file && <div className="file-ready"><span><ImagePlus size={17} />{file.name}</span><button className="button primary" disabled={!!busy} onClick={() => void transcribe()}>{busy === 'transcribe' ? <Busy>Lendo sua resolução…</Busy> : <><Sparkles size={16} />Ler minha resolução</>}</button></div>}
                <div className="upload-alternatives"><button className="text-button" onClick={() => { setLines(['', '']); setSample(null); setImage(null); setFile(null); setSource('manual'); setPhase(1) }}><Pencil size={15} />Prefiro digitar as linhas</button><span /> <button className="text-button" onClick={() => void example()} disabled={!!busy}><FileText size={15} />{busy === 'example' ? 'Abrindo…' : 'Explorar ScratchMath'}</button></div>
                <div className="privacy-inline"><ShieldCheck size={16} /><span>Sua foto é usada para a leitura e não fica salva no servidor.</span></div>
              </Card> : phase === 1 ? <Card className="review-card">
                <div className="card-heading"><div className="section-title"><CheckCheck size={20} /><h2>A leitura está fiel ao caderno?</h2></div><span className="pill">Conferência</span></div>
                <p className="card-intro">Comece pela equação do enunciado. Confira sinais, números e a ordem dos passos; preserve os erros que você escreveu.</p>
                {source === 'scratchmath' && sample && <div className="info-strip sample-provenance"><FileText size={17} /><div><strong>ScratchMath · amostra real 000</strong><p>{sample.description}</p><a href={sample.dataset_url} target="_blank" rel="noreferrer">Ver origem do dataset ↗</a></div></div>}
                {image && <div className="review-photo"><img src={image} alt="Resolução original para conferir a transcrição" /></div>}
                {sample && phase === 1 && <div className="line-origins">{sample.line_sources.map((origin, i) => <span key={i}>{i + 1}. {origin}</span>)}</div>}<div className="equation-editor">{lines.map((line, i) => <div className="edit-line" key={i}><span>{String(i + 1).padStart(2, '0')}</span><input aria-label={`Linha ${i + 1}`} value={line} placeholder={i === 0 ? 'Ex.: 2x + 4 = 10' : 'Próximo passo da sua resolução'} onChange={e => setLines(lines.map((s, j) => i === j ? e.target.value : s))} />{lines.length > 2 && <button className="icon-button" onClick={() => setLines(lines.filter((_, j) => j !== i))} aria-label={`Remover linha ${i + 1}`}><X size={14} /></button>}</div>)}</div>
                <button className="text-button add-line" onClick={() => setLines([...lines, ''])} disabled={lines.length >= 20}><Plus size={15} />Adicionar linha</button>
                <label className="consent"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /><span>Quero contribuir com o Mapa da turma.<small>Somente a categoria da dificuldade entra na visão agregada, sem foto ou identificação.</small></span></label>
                <div className="card-actions"><button className="button quiet" onClick={() => setPhase(0)} disabled={!!busy}>Voltar</button><button className="button primary" disabled={!!busy || lines.filter(s => s.trim()).length < 2} onClick={() => void confirm()}>{busy === 'confirm' ? <Busy>Conferindo os passos…</Busy> : <><Check size={17} />Conferi. Vamos revisar</>}</button></div>
              </Card> : session && <>
                <Card className="resolution-card"><div className="card-heading"><div className="section-title"><BookOpen size={20} /><h2>Sua resolução</h2></div><span className={'pill ' + (resolved ? 'success' : '')}>{resolved ? 'Concluída por você' : `Tentativa ${session.attempts.length}`}</span></div>
                  <div className="notebook-paper">{session.lines.map((line, i) => <div className={'equation-row ' + (analysis?.line === i + 1 ? 'highlight' : '')} key={i}><span className="line-number">{String(i + 1).padStart(2, '0')}</span><span className="equation">{line}</span>{analysis?.line === i + 1 ? <span className="review-tag"><Lightbulb size={13} />Olhe esta passagem</span> : <span className="line-decoration">{resolved ? <Check size={16} /> : ''}</span>}</div>)}</div>
                  <div className={'analysis-note ' + (resolved ? 'positive' : needsReview ? 'attention' : '')}><span className="analysis-icon">{resolved ? <CheckCheck size={22} /> : <Lightbulb size={21} />}</span><div><h3>{analysis?.title}</h3><p>{analysis?.detail}</p>{analysis?.label && <span className="hypothesis">Hipótese para investigar: {analysis.label.toLowerCase()}</span>}</div></div>
                </Card>
                {resolved ? <Card className="finished-card"><div className="finished-icon"><Sparkles size={26} /></div><div><h2>O raciocínio foi seu.</h2><p>Você revisou os passos e manteve a igualdade até isolar a incógnita. Leve esse jeito de conferir para o próximo exercício.</p></div><button className="button primary" onClick={reset}><Plus size={16} />Começar outra resolução</button></Card> : <Card className="retry-card"><div className="section-title"><Pencil size={19} /><h2>{needsReview ? 'Confira as linhas antes de seguir' : 'Agora, sua próxima tentativa'}</h2></div><p className="card-intro">{needsReview ? 'Corrija somente a transcrição que não corresponde ao seu caderno.' : 'Volte ao caderno, pense na pista e registre os passos que você refez.'}</p><label htmlFor="retry-lines" className="input-label">Uma igualdade por linha</label><textarea id="retry-lines" value={retry} onChange={e => setRetry(e.target.value)} rows={Math.max(3, Math.min(session.lines.length + 1, 7))} spellCheck={false} /><div className="retry-footer"><span><ShieldCheck size={14} />A resposta continua sendo construída por você.</span><button className="button primary" onClick={() => void attempt()} disabled={!!busy || retry.split('\n').filter(s => s.trim()).length < 2}>{busy === 'attempt' ? <Busy>Conferindo…</Busy> : <><CheckCheck size={16} />Conferir minha tentativa</>}</button></div></Card>}
                <div className="resolution-footnote"><label><input type="checkbox" checked={session.consent} disabled={!!busy} onChange={e => void toggleConsent(e.target.checked)} />Contribuir anonimamente com o mapa da turma</label><span>{session.attempts.length} {session.attempts.length === 1 ? 'tentativa registrada' : 'tentativas registradas'}</span></div>
                {session.attempts.length > 1 && <details className="card attempt-history"><summary><History size={16} />Ver o caminho das suas tentativas</summary>{session.attempts.map(a => <div className="past-attempt" key={a.number}><div><strong>Tentativa {a.number}</strong><span>{time(a.created_at)}</span></div><pre>{a.lines.join('\n')}</pre><p>{a.analysis.title}</p>{session.hints.filter(h => h.attempt === a.number).map((h, i) => <small key={i}>Pista {h.level}: {h.text}</small>)}</div>)}</details>}
              </>}
            </div>

            <aside className="guidance-column">
              <Card className="guidance-card"><div className="guide-heading"><div className="guide-icon"><Sparkles size={19} /></div><div><h2>Um espaço para pensar</h2><span>Seu apoio durante o caminho</span></div></div>
                {!session ? <><div className="guide-intro"><span className="quote-mark">“</span><p>Você não precisa acertar de primeira.<br /><strong>Precisa de espaço para tentar.</strong></p></div><div className="guide-steps"><div><span><Camera size={16} /></span><p>Mostre os passos que você fez.</p></div><div><span><Lightbulb size={16} /></span><p>Receba uma pergunta para pensar.</p></div><div><span><Pencil size={16} /></span><p>Revise e encontre seu próximo passo.</p></div></div><div className="guide-bottom"><BookOpen size={16} /><p>As pistas ajudam a pensar.<br />A resolução continua sendo sua.</p></div></> : <>
                  <div className="assistant-message initial"><span className="message-label">MATH TRACE</span><p>{resolved ? 'Você fez a revisão e chegou ao fim com seu próprio raciocínio. Que passagem ficou mais clara para você?' : needsReview ? 'Antes de investigar a conta, precisamos ter certeza de que o texto corresponde ao seu caderno.' : analysis?.status === 'progress' ? 'Seus passos mantêm a igualdade. Quer uma pergunta para pensar em como continuar?' : 'Vamos investigar essa passagem juntos? Peça uma pista, volte ao caderno e teste a sua ideia.'}</p></div>
                  <div className="hint-thread" aria-live="polite">{currentHints.map((h, i) => <div key={`${h.attempt}-${i}`} className="hint-entry">{h.question && <p className="student-question">{h.question}</p>}<div className="assistant-message hint-message"><div className="hint-label"><Lightbulb size={14} />Pista {h.level}<span>{h.source === 'ai' ? 'IA local' : 'Pergunta de apoio'}</span></div><p>{h.text}</p>{h.source === 'support' && <small>Usamos uma pergunta de apoio nesta rodada.</small>}</div></div>)}</div>
                  {!resolved && !needsReview && <div className="hint-controls"><label className="input-label" htmlFor="student-question">Quer contar onde travou? <span>(opcional)</span></label><textarea id="student-question" placeholder="O que não ficou claro para você?" value={question} maxLength={300} onChange={e => setQuestion(e.target.value)} rows={2} disabled={!!busy || !session.hint_available} /><button className="button primary full" onClick={() => void hint()} disabled={!!busy || !session.hint_available}>{busy === 'hint' ? <Busy>Pensando numa pergunta…</Busy> : <><Lightbulb size={17} />{currentHints.length ? 'Pedir outra pista' : 'Quero uma pista'}</>}</button><small className="hint-counter">{session.hints_this_attempt} de 3 pistas nesta tentativa</small>{!session.hint_available && <p className="hint-limit">Faça uma nova tentativa para continuar. Se ainda estiver difícil, conversar com o professor pode ajudar.</p>}</div>}
                  {!resolved && <button className="text-button teacher-help" onClick={() => void requestHelp()} disabled={!!busy || session.help_requested}><MessageCircle size={15} />{session.help_requested ? 'Ajuda sinalizada neste dispositivo' : 'Sinalizar que preciso de ajuda'}</button>}
                </>}
              </Card>
              <div className="small-note"><span className="note-index">LEMBRETE DO CADERNO</span><p>Entender onde você travou<br />também é <em>aprender.</em></p><div className="small-note-line" /></div>
            </aside>
          </div>
          <footer className="workspace-footer"><span>MATH TRACE</span><p>Aprender também é saber revisitar o caminho.</p><span>Protótipo local</span></footer>
        </>}

        {view === 'history' && <><div className="page-heading"><div><p className="eyebrow">CADA TENTATIVA CONTA</p><h1>Seu caminho fica registrado.</h1><p className="page-description">Retome uma resolução e observe como seu raciocínio mudou.</p></div><button className="button primary" onClick={reset}><Plus size={17} />Nova resolução</button></div><Card className="history-card">{history.length === 0 ? <div className="empty-state"><History size={34} /><h2>Seu caderno começa aqui</h2><p>As resoluções que você revisar neste dispositivo aparecerão nesta página.</p><button className="button secondary" onClick={reset}>Abrir meu caderno</button></div> : <div className="history-list">{history.map(item => <div className="history-row" key={item.id}><span className={'history-icon ' + (item.status === 'solved' ? 'solved' : '')}>{item.status === 'solved' ? <CheckCheck size={21} /> : <BookOpen size={21} />}</span><div><h3>{item.first_line}</h3><p>{time(item.updated_at)} · {item.attempt_count} {item.attempt_count === 1 ? 'tentativa' : 'tentativas'}</p></div><span className={'pill ' + (item.status === 'solved' ? 'success' : '')}>{item.status === 'solved' ? 'Concluída' : 'Em revisão'}</span><button className="button secondary small" onClick={() => void resume(item.id)} disabled={!!busy}>Retomar</button><button className="icon-button delete" aria-label={`Excluir resolução ${item.first_line}`} onClick={() => void work('delete', async () => { await api(`/sessions/${item.id}`, 'DELETE'); setHistory(history.filter(h => h.id !== item.id)); if (session?.id === item.id) { setSession(null); setPhase(0); setLines(['', '']); setSample(null); setImage(null); setFile(null); setSource('manual'); setRetry(''); setQuestion(''); setConsent(false) } })}><Trash2 size={16} /></button></div>)}</div>}</Card><p className="local-data-note"><ShieldCheck size={15} />Histórico local deste protótipo. Excluir uma resolução também retira sua contribuição do mapa.</p></>}

        {view === 'atlas' && <><div className="page-heading"><div><p className="eyebrow">UMA VISÃO PARA O PROFESSOR</p><h1>Onde os caminhos se encontram.</h1><p className="page-description">Dificuldades compartilhadas ajudam a escolher o que retomar na aula.</p></div><span className="pill"><ShieldCheck size={14} />Visão agregada</span></div><div className="atlas-notice"><Users size={19} /><p>Este protótipo reúne apenas contribuições autorizadas neste dispositivo. As categorias são hipóteses sobre os passos, não avaliações dos estudantes.</p></div><div className="stats-grid"><Card><span>Resoluções compartilhadas</span><strong>{atlas?.total ?? '—'}</strong><small>Somente com autorização</small></Card><Card><span>Caminhos concluídos</span><strong>{atlas?.solved ?? '—'}</strong><small>Após a revisão do estudante</small></Card><Card><span>Pedidos de apoio</span><strong>{atlas?.help_requested ?? '—'}</strong><small>Sinalizações locais</small></Card></div><Card className="atlas-chart"><div className="section-title"><Layers3 size={20} /><h2>Passagens que merecem uma conversa</h2></div>{!atlas?.categories.length ? <div className="empty-state"><Layers3 size={34} /><h3>O mapa cresce com as contribuições</h3><p>Ao revisar uma resolução, o estudante pode autorizar o compartilhamento anônimo da categoria.</p></div> : <div className="category-chart">{atlas.categories.map(c => <div className="category-row" key={c.id}><span>{c.label}</span><div className="bar-track"><div style={{ width: `${100 * c.count / Math.max(...atlas.categories.map(v => v.count))}%` }} /></div><strong>{c.count}</strong></div>)}</div>}<div className="privacy-inline"><ShieldCheck size={16} /><span>Esta visão não apresenta nomes, fotos, respostas ou um ranking de alunos.</span></div></Card></>}
      </main>
    </div>
    {modal && <div className="modal-overlay" onClick={() => setModal(null)}><section className="modal card" role="dialog" aria-modal="true" aria-labelledby="modal-title" onClick={e => e.stopPropagation()}><div className="card-heading"><h2 id="modal-title">{modal === 'help' ? 'Como a Math Trace ajuda você' : 'Conexão dos modelos locais'}</h2><button className="icon-button" onClick={() => setModal(null)} aria-label="Fechar janela"><X size={20} /></button></div>{modal === 'help' ? <div className="how-it-works"><p>Resolva no caderno, fotografe seus passos e confira a transcrição. A Math Trace compara as igualdades e usa perguntas para apoiar sua revisão.</p><ol><li>Mostre a resolução que você já tentou.</li><li>Confira se a leitura preservou o que escreveu.</li><li>Peça uma pista e volte ao seu raciocínio.</li><li>Registre uma nova tentativa para conferir o progresso.</li></ol><p>O recorte atual é de equações do primeiro grau em x. A leitura e as pistas podem errar: confira e converse com seu professor quando necessário.</p></div> : <div className="connection-details"><p>O protótipo usa o Ollama deste computador. A entrada manual e o exemplo continuam disponíveis quando a leitura de imagem não estiver pronta.</p><div><Camera size={19} /><span>Leitura de fotos<small>{health?.vision_model || 'Qwen2.5-VL 3B'}</small></span><b className={health?.vision_ready ? 'ready' : ''}>{health?.vision_ready ? 'Disponível' : 'Indisponível'}</b></div><div><Sparkles size={19} /><span>Perguntas da IA<small>{health?.hint_model || 'Qwen2.5 1.5B'}</small></span><b className={health?.hint_ready ? 'ready' : ''}>{health?.hint_ready ? 'Disponível' : 'Indisponível'}</b></div><p className="connection-note">Se uma pergunta da IA não passar pelo filtro ou houver falha de conexão, a Math Trace usa uma pergunta de apoio identificada na tela.</p><button className="button secondary" onClick={() => void refreshHealth()}><RefreshCw size={15} />Verificar novamente</button></div>}</section></div>}
  </div>
}
