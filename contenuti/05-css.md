# Lo stile: CSS, layout e responsive
area: interfaccia
summary: Variabili CSS, box model, flexbox e grid, selettori avanzati, pseudo-elementi, media query, animazioni.

Tutto lo stile è in **un solo file**, `static/css/style.css`, diviso in **18 sezioni numerate**
(l'indice è in cima al file). L'idea visiva: una scrivania di legno con sopra fogli di carta, cartone e
nastro adesivo, scritti con inchiostro scuro e una penna blu. Le texture sono foto vere, con licenza
libera (CC0).

:::corso
Selettori (elemento, classe, id, discendente, figlio, attributo, pseudo-classi): slide CSS 1 (04),
p. 16-27. Unità (px, %, em, rem): slide 04, p. 28-30. Specificità, ereditarietà, cascata,
`!important`: slide CSS 2 (05), p. 18-33. Box model: slide 05, p. 4 e 34-36. `position`: slide 05,
p. 37-42.
:::

:::oltre
Flexbox, grid, media query, variabili CSS, transizioni, animazioni, `transform`, `box-sizing`,
pseudo-elementi `::before`, unità `vh`/`dvh`: **non sono nelle slide**. Li usiamo perché servono a
un'interfaccia responsive moderna: all'orale vanno saputi spiegare.
:::

## Le variabili: cambiare un valore ovunque
code: static/css/style.css | 2. Design tokens | --tabbar-height: 64px;
mark: :root { ;; --accent: #2e4b9b; ;; --late: #b3261e; ;; --space-4: 16px; ;; --border: 2px solid var(--ink);
app: /loans
login: fede

`:root` è l'elemento radice (`<html>`). Le proprietà che iniziano con `--` sono **variabili CSS**
(*custom properties*): le definiamo qui una volta e le usiamo ovunque con `var(--nome)`.

- **Colori**: `--ink` per testo e bordi, `--accent` il blu della penna (l'unico colore d'accento),
  `--ok`/`--soon`/`--late` **solo** per il semaforo dei prestiti.
- **Texture**: `--tex-paper: url(...)` ecc., le immagini di carta, cartone, muro, legno.
- **Font**: tre famiglie con le alternative di riserva (*fallback*): `"Fraunces", Georgia, serif`.
- **Spazi**: una griglia di 4 px (`--space-1` = 4px … `--space-8` = 32px). Usare sempre questi
  valori rende gli allineamenti coerenti.
- **Forme, ombre, tempi**: raggi, bordo, ombre, durate e curve delle animazioni.

:::paradigma
Sono i **design token**: un unico posto per le decisioni di stile. Per cambiare il blu in tutta l'app
basta una riga. Il commento vicino a `--ink-soft` ricorda che il contrasto è 7:1 sulla carta (le
linee guida WCAG chiedono almeno 4,5:1).
:::

:::orale
The design tokens are CSS custom properties defined on :root: colours, textures, fonts, a 4 pixel
spacing scale, radii, shadows and animation timings. Every rule uses them with var(), so a change in
one place updates the whole app.
:::

## Le basi: box model e accessibilità
code: static/css/style.css | 3. Base and accessibility helpers | .skip-link:focus { > }
mark: box-sizing: border-box; ;; [hidden] { ;; :focus-visible { ;; .visually-hidden {
app: /friends
highlight: .search
login: fede

- `box-sizing: border-box` su tutti gli elementi (`*`, `::before`, `::after`): `width` comprende anche
  padding e bordo. Con il valore predefinito (`content-box`) un elemento largo 100% con del padding
  uscirebbe dal contenitore. È il **box model** reso prevedibile.
- `html, body { overflow: hidden }`: la pagina non scorre mai; scorre solo la parte centrale
  dell'app, come in un'app vera (sezione 4).
- `[hidden] { display: none !important }`: un **selettore di attributo**. Garantisce che l'attributo
  `hidden` nasconda sempre, anche se un'altra regola nostra imposta `display: flex`. Il JavaScript usa
  `hidden` di continuo.
- `:focus-visible`: un contorno blu ben visibile **quando navighi con la tastiera**. Non lo togliamo
  mai.
- `.visually-hidden`: nasconde agli occhi ma non agli screen reader (etichette, testi di supporto).

:::corso
`!important` e la cascata: slide 05, p. 31-33. Selettore di attributo: slide 04, p. 27. `:focus` e
`:hover`: laboratorio CSS (06), p. 2.
:::

:::orale
We use box-sizing border-box everywhere so widths include padding and borders. An attribute selector
makes sure the hidden attribute always hides an element. focus-visible gives keyboard users a clear
outline, and visually-hidden hides text from the eyes but not from screen readers.
:::

## Il telaio dell'app: flexbox e altezza del telefono
code: static/css/style.css | 4. App frame | 5. Page header
mark: height: 100dvh; ;; display: flex; ;; flex-direction: column; ;; overflow-y: auto; ;; @media (min-width: 560px) {
app: /loans
highlight: .scroller
login: fede

L'app è una **colonna** larga al massimo 480 px, centrata, alta quanto lo schermo.

- `height: 100vh; height: 100dvh;`: la seconda riga vince sui browser che la capiscono. `dvh` è
  l'altezza **visibile** sul telefono, senza le barre del browser; chi non la conosce usa `vh`. Si
  chiama *progressive enhancement*.
- `.app` è un contenitore **flex in colonna**: sopra `.scroller`, sotto la barra delle schede.
- `.scroller { flex: 1; min-height: 0; overflow-y: auto }`: prende **tutto lo spazio rimasto** e
  scorre da solo. Così la barra in basso **non si muove mai**. `min-height: 0` serve perché un figlio
  flex, di base, non si restringe sotto il suo contenuto.
- `@media (min-width: 560px)`: su schermi larghi la colonna "galleggia" sulla scrivania, con margini
  e angoli arrotondati, come un quaderno.

:::paradigma
**Mobile first**: le regole di base sono per il telefono, le media query **aggiungono** per gli
schermi più grandi (`min-width`).
:::

:::orale
The app frame is a flex column with the height of the visible screen, using dvh with vh as a fallback.
The scroller takes the remaining space with flex 1 and scrolls on its own, so the tab bar never
moves. It is mobile first: a min-width media query adds the floating notebook look on larger screens.
:::

## I bottoni: un'ombra che si schiaccia
code: static/css/style.css | 7. Buttons | animation: spin 700ms linear infinite;
mark: box-shadow: var(--shadow-button); ;; min-height: 48px; ;; .button:active { ;; transform: translateY(2px); ;; .button.is-loading::before {
app: /loans
highlight: .header-action
login: fede

- L'ombra dei bottoni è **solida** (`0 3px 0 var(--ink)`, senza sfocatura): sembra lo spessore del
  bottone. Con `:active` (mentre lo premi) il bottone scende di 2 px e l'ombra si accorcia: sembra
  premuto davvero.
- `transition: transform ..., box-shadow ...`: il cambiamento non è a scatto ma dura 150 ms.
- `min-height: 48px` (44 per i piccoli): la misura minima consigliata per un bersaglio da toccare
  col dito.
- `touch-action: manipulation`: sul telefono toglie il ritardo che il browser aspetta per capire se
  stai facendo doppio tocco.
- `.button.is-loading::before`: quando il JS aggiunge la classe `is-loading`, un **pseudo-elemento**
  disegna una rotellina che gira (`animation: spin`) prima del testo "Saving…".

:::orale
Buttons have a solid shadow that shrinks on the active pseudo-class, so they look physically pressed,
with a short transition. They are at least 44 to 48 pixels tall for touch. The loading state uses a
::before pseudo-element with a spinning animation.
:::

## Un selettore furbo: il radio scelto
code: static/css/style.css | /* The chosen segment is a little card of paper | outline-offset: 2px;
mark: .segments-form input:checked + .segment ;; opacity: 0; ;; .segments-form input:focus-visible + .segment
app: /loans/new
highlight: .segments-form
login: fede

"Object / Money" nel modulo sono radio button, ma sembrano due pulsanti. Come?

- `input:checked + .segment`: `+` è il **selettore del fratello adiacente**: "l'elemento `.segment`
  che viene **subito dopo** un input selezionato". Nell'HTML ogni `<input>` è seguito dalla sua
  `<label class="segment">`, quindi la label del radio scelto diventa il "cartoncino" attivo.
  **Zero JavaScript.**
- Il radio vero è invisibile (`opacity: 0`) ma resta nel documento: si seleziona cliccando la label
  e funziona con le frecce della tastiera.
- `input:focus-visible + .segment`: chi usa la tastiera vede il contorno sulla label.
- La stessa regola, con la classe `.is-active`, colora le schede "I lent / I borrowed", che invece
  sono bottoni gestiti dal JS.

:::trappola
"Perché non avete nascosto il radio con `display: none`?" Perché con `display: none` non
riceverebbe più il focus: chi usa la tastiera non potrebbe scegliere.
:::

:::orale
The segmented control uses real radio buttons. The adjacent sibling selector, input:checked plus
.segment, styles the label right after the checked radio, with no JavaScript. The radios are
transparent instead of display none, so they still work with the keyboard.
:::

## Il semaforo: colore e parole
code: static/css/style.css | /* Status: neutral background | .status-returned { color: var(--ink-soft); }
mark: background: currentColor; ;; .status-overdue { color: var(--late); }
app: /loans
highlight: .status-pill
login: fede

- Lo sfondo della pillola è **neutro**; il colore è sul pallino e sul testo.
- `background: currentColor` per il pallino: usa il colore del testo del genitore. Basta cambiare il
  `color` della classe di stato (`.status-overdue { color: var(--late) }`) e cambiano insieme testo e
  pallino.
- I nomi delle classi vengono dal server: `status-{{ loan.status }}` diventa `status-overdue`.

:::orale
The status pill has a neutral background and the meaning is in the dot and the words. The dot uses
currentColor, so each status class only sets one colour. The class name comes from the server.
:::

## Il Wall: CSS grid e biglietti storti
code: static/css/style.css | 15. Wall of Shame: a real wall > .wall-grid { | .wall-note:active { > }
mark: display: grid; ;; grid-template-columns: repeat(2, minmax(0, 1fr)); ;; transform: rotate(var(--tilt, 0deg)); ;; .wall-note:hover {
app: /wall
highlight: .wall-grid
login: fede

- `display: grid` con `grid-template-columns: repeat(2, minmax(0, 1fr))`: **due colonne uguali**.
  `1fr` è "una parte dello spazio libero"; `minmax(0, 1fr)` impedisce che un nome lungo allarghi una
  colonna.
- `gap: 32px 16px`: spazio tra le righe e tra le colonne, senza margini sui singoli biglietti.
- `transform: rotate(var(--tilt, 0deg))`: la rotazione arriva dal server attraverso la variabile
  `--tilt` scritta nell'HTML (`0deg` è il valore di riserva).
- `:hover` raddrizza e ingrandisce leggermente il biglietto, `:active` lo "schiaccia". La
  `transition` rende il movimento morbido.
- `position: relative` sul biglietto serve per posizionare il nastro (`position: absolute`) rispetto
  al biglietto stesso.

:::paradigma
**Flexbox** è per una dimensione (una riga o una colonna: la cornice dell'app, la barra in basso).
**Grid** è per due dimensioni (righe *e* colonne: il Wall, i dati del prestito).
:::

:::orale
The wall is a CSS grid with two equal columns, using repeat and minmax with fr units, and a gap.
Each note is rotated with transform rotate and the --tilt variable that comes from the server. Hover
and active states straighten and scale the note with a transition. Flexbox is for one dimension, grid
for two.
:::

## Il nastro adesivo: clip-path e nth-child
code: static/css/style.css | /* A strip of masking tape | .wall-note:nth-child(even) .tape { > }
mark: position: absolute; ;; transform: translateX(-50%) rotate(-4deg); ;; clip-path: polygon(
app: /wall
highlight: .tape
login: fede

- `position: absolute; top: -12px; left: 50%`: il nastro sta **sopra** il bordo del biglietto, al
  centro. `translateX(-50%)` lo sposta indietro di metà della sua larghezza: è il modo classico per
  centrare un elemento assoluto.
- La texture è una foto vera di carta kraft, leggermente trasparente (`opacity: 0.88`).
- `clip-path: polygon(...)`: ritaglia il rettangolo con un poligono a zig-zag, così le estremità
  sembrano **strappate a mano**.
- `.wall-note:nth-child(even) .tape`: sui biglietti pari il nastro è inclinato dall'altra parte. È
  una **pseudo-classe strutturale**: niente classi in più nell'HTML.

:::corso
`position` relative e absolute: slide 05, p. 37-42. Pseudo-classi: slide 04, p. 26 (`nth-child` non
c'è, è della stessa famiglia).
:::

:::orale
The tape is absolutely positioned on top of the note and centred with left 50% and translateX minus
50%. clip-path with a polygon gives it torn edges, and nth-child(even) tilts every other tape the
other way without extra classes.
:::

## Responsive: tre colonne sul computer
code: static/css/style.css | /* On a computer, the wall gets wider | padding-inline: var(--space-6);
mark: @media (min-width: 800px) { ;; max-width: 760px; ;; grid-template-columns: repeat(3, minmax(0, 1fr));
app: /wall
highlight: .wall-grid
login: fede

Una **media query** applica delle regole solo quando la condizione è vera. Da 800 px in su:

- la colonna del Wall si allarga da 480 a 760 px (solo sulla pagina Wall, grazie a `.page-wall`);
- la griglia passa da 2 a **3 colonne**.

Il resto delle regole resta uguale: cambiamo solo quello che serve. Sul telefono 2 colonne, sul
computer 3: la stessa pagina si adatta allo schermo.

:::trappola
"Come avete testato il responsive?" Con gli strumenti per sviluppatori del browser (vista dispositivo)
e su un telefono vero, aprendo l'app dalla rete locale.
:::

:::orale
Responsive design is done with min-width media queries: from 800 pixels the wall column gets wider
and the grid switches from two to three columns. Only the rules that change are inside the query.
:::

## La scheda attiva: un pseudo-elemento
code: static/css/style.css | /* The current tab: a cream paper label stuck on the cardboard, | .tab.is-active span { > }
mark: .tab.is-active::before { ;; content: ""; ;; z-index: -1; ;; animation: tab-stick var(--normal) var(--ease-out);
app: /friends
highlight: .tabbar
login: fede

Nella barra in basso, la scheda attiva è un'etichetta di carta "incollata" sul cartone, che sporge
verso l'alto.

- `::before` è un **pseudo-elemento**: un elemento in più creato dal CSS, senza toccare l'HTML.
  `content: ""` è obbligatorio perché esista.
- `position: absolute; inset: -12px 4px 2px`: occupa tutta la scheda e sporge di 12 px sopra.
- `z-index: -1` lo mette **dietro** icona e testo. Funziona solo dentro la scheda grazie a
  `isolation: isolate` sulla `.tab`, che crea un nuovo *contesto di sovrapposizione*: senza,
  l'etichetta finirebbe dietro la barra intera.
- `animation: tab-stick`: quando si apre una pagina, l'etichetta "si attacca" ruotando e ingrandendosi.
- Icona e testo salgono di qualche pixel (`translateY`).

:::orale
The active tab uses a ::before pseudo-element with empty content, absolutely positioned behind the
icon with z-index minus one. isolation isolate on the tab keeps it inside the tab's stacking context.
A keyframe animation makes the label stick on when the page opens.
:::

## Le animazioni, e chi non le vuole
code: static/css/style.css | 18. Animations (all of them | transition-duration: 1ms !important;
mark: @keyframes stamp { ;; @keyframes shake { ;; @media (prefers-reduced-motion: reduce) {
app: /loans
login: fede

- `@keyframes nome { from {…} to {…} }` descrive un'animazione; un elemento la usa con
  `animation: nome durata curva`. Le nostre sono brevi (150-300 ms) e hanno sempre un **significato**:
  il foglio "New loan" che sale, il **timbro** "Returned" che cade dall'alto, una riga che compare
  quando sposti un amico (`pop-in`), il bottone che **trema** se il server non risponde (`shake`).
- Animiamo solo `transform` e `opacity`: il browser li gestisce senza ricalcolare la pagina, quindi
  sono fluidi anche sul telefono.
- `@media (prefers-reduced-motion: reduce)`: se l'utente ha chiesto al sistema operativo di **ridurre
  il movimento** (per chi soffre di nausea o vertigini), tutte le animazioni durano 1 ms.

:::orale
Animations are short keyframes that always mean something: the sheet slides up, the returned stamp
lands, a button shakes on error. We only animate transform and opacity for smooth performance, and a
prefers-reduced-motion media query switches them off for users who ask for less motion.
:::

## Il timbro "Returned"
code: static/css/style.css | 12. Loan detail and the > .returned-stamp { | filter: saturate(0.6);
mark: position: absolute; ;; transform: translate(-50%, -50%) rotate(-12deg); ;; pointer-events: none; ;; .just-returned .returned-stamp {
app: /loans/10
highlight: #returned-stamp
login: fede

Quando un prestito è chiuso, sopra il foglio compare un timbro verde, storto, come quelli di gomma.

- `position: absolute` rispetto all'articolo (che ha `position: relative`), centrato con
  `translate(-50%, -50%)` e ruotato di -12°.
- `pointer-events: none`: il timbro non blocca i clic sotto di lui.
- `.just-returned .returned-stamp { animation: stamp ... }`: l'animazione parte **solo** quando il JS
  aggiunge la classe `just-returned`, cioè quando premi il bottone. Se apri un prestito già restituito
  (qui a destra, la felpa) il timbro c'è già, fermo.
- `filter: saturate(0.6)`: la foto di un prestito chiuso diventa un po' sbiadita.

:::orale
The returned stamp is absolutely positioned over the card, centred with translate and rotated. It
ignores clicks with pointer-events none. Its animation only runs when JavaScript adds the
just-returned class, so a loan that was already returned shows the stamp without animation.
:::
