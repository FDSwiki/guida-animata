# L'interattività: JavaScript nel browser
area: server
summary: DOM, eventi, delegazione, validazione lato client, fetch asincrono con async/await e risposte JSON.

Il JavaScript sta in `static/js/`: **quattro file piccoli, uno per funzione della pagina**. Ogni
template carica solo il suo con `{% block scripts %}`. Niente librerie, niente framework: JavaScript
"vanilla" che lavora direttamente sul **DOM**, l'albero di oggetti che il browser costruisce dall'HTML.

L'app funziona anche se il JavaScript non c'è: i moduli si inviano comunque e il server controlla
tutto. Il JS rende l'esperienza più rapida e piacevole (*progressive enhancement*).

:::corso
DOM: slide JS 2 (08), p. 15-18. Trovare elementi (`getElementById`, `querySelectorAll`): p. 23. Creare
e aggiungere elementi: p. 24. Eventi (`onclick`, `onchange`, `window.onload`): p. 21 e 28-30. `let`,
`const`, `var`: slide JS 1 (07), p. 8-9 e 18. Funzioni e arrow function: slide 08, p. 6-7.
`forEach`: slide 08, p. 6.
:::

:::oltre
Non sono nelle slide: `addEventListener`, l'oggetto evento, `preventDefault`, la delegazione degli
eventi, `closest`, `classList`, `dataset`, `fetch`, Promise, `async`/`await`, JSON. Le slide usano
gli attributi `onclick` nell'HTML; noi teniamo il JavaScript **separato** dall'HTML con
`addEventListener`, che è la pratica consigliata.
:::

## Le schede "I lent / I borrowed"
code: static/js/segments.js | const segments = | showPanel("borrowed");
mark: document.querySelectorAll(".segment[data-panel]") ;; segment.classList.toggle("is-active", isActive); ;; segment.addEventListener("click", function () { ;; history.replaceState(null, "", "#" + segment.dataset.panel); ;; if (location.hash === "#borrowed") {
flow: browser > js > browser
on-browser: templates/loans/list.html | <div class="segments" role="tablist" aria-label="Loans"> | </div>
on-js: static/js/segments.js | segment.addEventListener("click", function () { | +3
app: /loans
highlight: .segments
login: fede

Il file più corto, e mostra già quasi tutto.

- `document.querySelectorAll(".segment[data-panel]")` trova i due bottoni con un **selettore CSS**:
  JavaScript e CSS parlano la stessa lingua per trovare gli elementi.
- `showPanel(name)` aggiorna tre cose per ogni scheda: la classe `is-active` (lo stile),
  `aria-selected` (per gli screen reader) e l'attributo `hidden` del pannello collegato.
- `segment.dataset.panel` legge l'attributo HTML `data-panel="lent"`: `dataset` è il ponte tra gli
  attributi `data-*` e il JavaScript.
- `addEventListener("click", function () {...})`: la funzione **non** parte subito, viene
  **registrata** e il browser la chiamerà a ogni clic.
- `history.replaceState(null, "", "#borrowed")` scrive la scheda nell'indirizzo senza ricaricare la
  pagina. Così, se ricarichi o torni indietro, `location.hash` riapre la stessa scheda.

:::paradigma
**Programmazione a eventi**: il codice si divide in "preparo" (trovo gli elementi, registro i
listener) e "reagisco" (le funzioni chiamate dal browser quando succede qualcosa).
:::

:::orale
segments.js finds the two tab buttons with querySelectorAll and registers a click listener on each.
showPanel toggles the active class and aria-selected and the hidden attribute of the panels. The
choice is saved in the URL hash with history.replaceState, so a reload keeps the same list.
:::

## Il modulo che cambia: un solo listener
code: static/js/loan-form.js | const form = document.getElementById("loan-form"); | showBorrowerInput();
mark: form.querySelector("input[name=category]:checked").value ;; group.hidden = group.dataset.category !== category; ;; form.addEventListener("change", function (event) { ;; if (event.target.name === "category") {
flow: browser > js > browser
on-browser: templates/loans/new.html | <fieldset class="segments segments-form"> | </fieldset>
on-js: static/js/loan-form.js | form.addEventListener("change", function (event) { | +7
app: /loans/new
highlight: .segments-form
login: fede

Quando scegli "Money", spariscono foto e quantità e compare l'importo. Nessuna richiesta al server:
tutti i campi sono già nella pagina, il JS ne nasconde alcuni.

- `input[name=category]:checked` è un selettore: "il radio della categoria selezionato". Il suo
  `.value` è `"object"` o `"money"`.
- Per ogni gruppo di campi, `group.hidden = group.dataset.category !== category`: nascosto se il suo
  `data-category` non è quello scelto. Una riga, nessun `if`.
- **Un solo listener** sul `form` intero, per l'evento `change`. Quando cambia un qualsiasi campo,
  l'evento "risale" fino al form (*bubbling*), e `event.target` dice quale campo è cambiato. Così non
  serve un listener per ogni radio.
- Le due funzioni vengono chiamate anche **subito**, al caricamento: se il server rimostra il modulo
  con un errore su "Money", la pagina parte già con i campi giusti.

:::paradigma
**Delegazione degli eventi**: un listener su un antenato invece di tanti sugli elementi, grazie al
*bubbling*. Meno codice, e funziona anche per elementi aggiunti dopo.
:::

:::orale
loan-form.js shows only the fields of the chosen category by setting the hidden attribute from the
data-category attributes. It uses one change listener on the whole form, thanks to event bubbling,
and checks event.target to know which input changed. The functions also run once on load.
:::

## L'anteprima della foto
code: static/js/loan-form.js | const photoInput = document.getElementById("photo"); | photoDrop.classList.add("has-photo");
mark: const file = photoInput.files[0]; ;; URL.createObjectURL(file)
app: /loans/new
highlight: .photo-drop
login: fede

Appena scatti o scegli una foto, compare dentro il riquadro, **prima** di inviarla al server.

- `photoInput.files[0]` è il file scelto (un input file può contenerne più di uno).
- `URL.createObjectURL(file)` crea un indirizzo temporaneo che punta al file **nel tuo computer**: lo
  mettiamo come `src` dell'immagine di anteprima. Nessun caricamento, è istantaneo.
- `classList.add("has-photo")` cambia lo stile del riquadro.

:::orale
When a photo is chosen, URL.createObjectURL creates a temporary local URL for the file, which we put
in the preview image's src, so the user sees the picture before it is uploaded.
:::

## Controllare prima di inviare
code: static/js/loan-form.js | function setFieldError(input, message) { | return true;
mark: input.closest(".field") ;; document.createElement("p") ;; error.textContent = message; ;; rules.forEach(function ([input, message]) { ;; firstWrong.focus();
app: /loans/new
highlight: #loan-form
login: fede

Prima dell'invio controlliamo i campi nel browser, con **le stesse regole** di `validate_loan_form`
in Python (il commento lo dice): l'utente vede l'errore subito, senza aspettare il server.

- `setFieldError` trova il contenitore del campo con `input.closest(".field")` (risale l'albero fino
  al primo antenato con quella classe), cerca il paragrafo d'errore e, se non c'è, **lo crea**
  (`createElement` + `appendChild`). Poi scrive il messaggio con `textContent`.
- `checkForm` costruisce una lista di regole: coppie `[campo, messaggio]`, dove il messaggio è `""` se
  il campo va bene. Le scorre con `forEach` e ricorda il **primo** campo sbagliato.
- `firstWrong.focus()` porta il cursore lì: con la tastiera o uno screen reader arrivi subito al
  problema.
- `function ([input, message])` è una **destrutturazione**: prende la coppia e la divide in due
  variabili.

Il commento su `form.elements["title"]` racconta una trappola vera: `form.title` non è il campo
"title", ma l'attributo `title` del form stesso.

:::trappola
"Se controllate nel browser, perché controllare anche sul server?" Perché il JavaScript si può
spegnere o modificare, e una richiesta si può mandare senza browser. Il controllo nel browser è per
la **comodità**, quello sul server per la **sicurezza**.
:::

:::orale
Before submitting, checkForm applies the same rules as the Python validation and shows each error
under its field, creating the error paragraph if needed. It focuses the first wrong field. This is
for user experience only: the server validates everything again because the browser can be bypassed.
:::

## L'invio: preventDefault e il bottone che aspetta
code: static/js/loan-form.js | form.addEventListener("submit", function (event) { | button.textContent = photoInput.files.length
mark: event.preventDefault(); ;; button.disabled = true; ;; button.classList.add("is-loading");
app: /loans/new
highlight: #save-button
login: fede

- L'evento `submit` parte quando premi "Save loan", **prima** che il browser invii il modulo.
- Se `checkForm()` trova errori, `event.preventDefault()` **annulla** il comportamento predefinito:
  il modulo non parte.
- Se è tutto a posto, lasciamo che il browser invii normalmente (una richiesta POST classica, la
  pagina cambia). Intanto il bottone si disattiva, mostra la rotellina (`is-loading`) e il testo
  "Cutting out your photo…": lo scontorno richiede qualche secondo, e così l'utente non preme due
  volte.

:::orale
On submit, if checkForm fails, event.preventDefault stops the form from being sent. Otherwise the
browser submits it normally, and we disable the button and show a loading state, because background
removal takes a few seconds and we don't want a double submit.
:::

## La ricerca tra le persone
code: static/js/friends.js | const searchInput = | searchEmpty.hidden = visibleCount > 0;
mark: searchInput.addEventListener("input", function () { ;; row.dataset.name.includes(text) ;; row.hidden = !matches;
flow: browser > js > browser
on-browser: templates/friends.html | <div class="search"> | </div>
on-js: static/js/friends.js | searchInput.addEventListener("input", function () { | searchEmpty.hidden = visibleCount > 0;
app: /friends
highlight: .search
login: fede

- L'evento `input` parte a **ogni tasto** (anche incollando o cancellando), non solo alla fine come
  `change`.
- Per ogni riga `.person`, confrontiamo il testo scritto (in minuscolo, senza spazi ai lati) con
  `data-name`, che il server ha già scritto in minuscolo. `includes` cerca in qualunque punto del nome.
- `row.hidden = !matches` nasconde chi non corrisponde. Contiamo quanti restano: se nessuno, compare
  "Nobody with that name."

Filtra le righe già presenti nella pagina: nessuna richiesta al server.

:::orale
The search box listens to the input event, which fires on every keystroke. Each person row has a
lowercase data-name, and we hide the rows that do not include the typed text, showing a message when
nothing matches. It works on the page only, without calling the server.
:::

## Aggiungere un amico senza ricaricare: fetch
code: static/js/friends.js | // One listener on the whole page | button.disabled = false;
mark: document.addEventListener("click", async function (event) { ;; event.target.closest("button[data-user-id]") ;; const response = await fetch( ;; if (!response.ok) { ;; const result = await response.json(); ;; } finally {
flow: browser > js > flask > db > js > browser
on-browser: templates/friends.html | {% macro person_row(person, is_friend) %} | {% endmacro %}
on-js: static/js/friends.js | const response = await fetch( | const result = await response.json();
on-flask: app.py | @app.route("/friends/<int:user_id>/add", methods=["POST"]) | +2
on-db: app.py | def add_friend(user_id): > db.execute("INSERT OR IGNORE | db.commit()
app: /friends
highlight: .people
login: fede

È il cuore asincrono dell'app.

1. **Delegazione**: un solo listener `click` su tutto il `document`. `event.target.closest(
   "button[data-user-id]")` controlla se il clic è avvenuto su (o dentro) un bottone di una persona.
   Funziona anche per i bottoni **spostati** da una lista all'altra dopo il caricamento.
2. **Conferma**: togliere un amico chiede un secondo tocco ("Remove?") entro 3 secondi
   (`setTimeout`). Aggiungere no: si annulla facilmente.
3. **La richiesta**: `fetch("/friends/3/add", { method: "POST" })` chiama il server **in background**.
   `await` aspetta la risposta **senza bloccare** la pagina: la funzione è dichiarata `async` per
   poterlo usare.
4. `response.ok` è vero per i codici 200-299. Se no, lanciamo un errore con `throw`.
5. `await response.json()` legge il corpo JSON (`{"ok": true, "is_friend": true}`) e lo trasforma in
   un oggetto JavaScript.
6. Aggiorniamo il bottone e spostiamo la riga (prossimo passo).
7. `catch`: se qualcosa va storto (rete, server), il bottone **trema** (classe `shake`).
   `finally` si esegue **sempre**: riattiva il bottone, disattivato durante l'attesa.

:::metafora
`fetch` è mandare un messaggio e continuare a lavorare: `await` è "quando arriva la risposta,
riprendi da qui". Nel frattempo la pagina resta usabile.
:::

:::paradigma
**Asincrono**: `fetch` restituisce una *Promise* (una promessa di un valore futuro). `async`/`await`
permette di scrivere codice asincrono che si legge come quello normale, dall'alto in basso, con
`try`/`catch` per gli errori.
:::

:::orale
friends.js uses event delegation: one click listener on the document and closest to find the person's
button. It sends a POST with fetch and awaits the response without blocking the page, checks
response.ok, parses the JSON and updates the page. Errors make the button shake, and finally
re-enables it. Removing a friend asks for a second tap.
:::

## Aggiornare la pagina: il DOM in azione
code: static/js/friends.js | /* Change the look and the label of a button | document.getElementById("others-empty").hidden
mark: button.dataset.isFriend = isFriend ? "true" : "false"; ;; button.classList.toggle("is-friend", isFriend); ;; targetList.insertBefore(row, next || null); ;; row.classList.add("pop-in");
app: /friends
highlight: #friends-list
login: fede

Dopo la risposta del server la pagina cambia **senza essere ricaricata**: modifichiamo direttamente il
DOM.

- `updateButton` cambia testo, `data-is-friend`, `aria-label` e le classi del bottone in base a
  quello che ha risposto il **server** (`result.is_friend`), non a quello che ci aspettavamo.
- `classList.toggle("is-friend", isFriend)`: con il secondo argomento, aggiunge la classe se è
  vero e la toglie se è falso.
- `moveRow` sposta la riga nell'altra lista **mantenendo l'ordine alfabetico**: con `find` trova la
  prima riga con un nome "più grande" e con `insertBefore` mette la nuova riga prima di lei (`null` =
  in fondo). Un elemento già nella pagina, se inserito altrove, viene **spostato**, non copiato.
- `pop-in` fa una piccola animazione di comparsa; le frasi "lista vuota" si mostrano o nascondono.

:::trappola
"Perché `textContent` e non `innerHTML`?" `textContent` inserisce **testo**, mai HTML: anche se un
nome contenesse `<script>`, verrebbe mostrato come testo. Con `innerHTML` sarebbe un rischio XSS.
:::

:::orale
After the response we update the DOM directly: updateButton sets the text, data attribute,
aria-label and classes from the server's answer, and moveRow moves the row to the other list in
alphabetical order with find and insertBefore. We always write text with textContent, never
innerHTML.
:::

## "Mark as returned": fetch e risposta JSON
code: static/js/return-loan.js | const returnButton = | returnButton.disabled = false;
mark: if (returnButton) { ;; headers: { "Accept": "application/json" }, ;; if (!response.ok || !result.ok) { ;; loan.classList.add("is-returned", "just-returned"); ;; document.getElementById("returned-stamp").hidden = false;
flow: browser > js > flask > python > db > js > browser
on-browser: templates/loans/detail.html | id="return-button" | </button>
on-js: static/js/return-loan.js | const response = await fetch( | });
on-flask: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | +2
on-python: app.py | def return_loan(loan_id): > loan = get_visible_loan(loan_id) | return jsonify(ok=False, error="Only the lender can do this."), 403
on-db: app.py | db.execute("UPDATE loans SET returned_at = ? WHERE id = ?" | db.commit()
app: /loans/2
highlight: #return-button
login: fede

- `if (returnButton)`: il bottone esiste solo per chi ha prestato. Lo stesso file è caricato per tutti
  i prestiti, quindi controlliamo prima di usarlo.
- Il bottone si disattiva subito: niente doppi clic durante l'attesa.
- `fetch(..., { method: "POST", headers: { "Accept": "application/json" } })`: l'intestazione
  `Accept` dice al server "voglio JSON". È quello che `login_required` controlla: se la sessione è
  scaduta, risponde un JSON 401 invece della pagina di login.
- **Fiducia solo nella risposta vera**: controlliamo **sia** `response.ok` (il codice HTTP) **sia**
  `result.ok` (quello che dice il server). Solo allora mostriamo il timbro.
- Successo: due classi sull'articolo (`is-returned` per lo stile, `just-returned` per far partire
  l'animazione del timbro), nascondiamo stato e bottone, mostriamo il timbro togliendo `hidden`.
- Errore: compare il messaggio (con `role="alert"`) e il bottone torna attivo per riprovare.

:::orale
return-loan.js sends a POST with fetch and an Accept header asking for JSON, so an expired session
gets a 401 JSON error instead of the login page. It trusts the result only if both the HTTP status and
the ok field in the JSON are true. Then it adds classes that trigger the stamp animation and shows the
stamp, all without reloading the page.
:::
