# Il viaggio completo: un tocco, dal bottone al database e ritorno
area: tutti
summary: "Mark as returned" seguito in ogni file: template, JavaScript, Flask, permessi, SQL, JSON, CSS.

Questo capitolo è la **demo perfetta per l'orale**: un'azione sola che attraversa tutti i linguaggi
del progetto. Se la prof chiede "mostrateci come funziona una funzionalità dall'inizio alla fine",
raccontate questa.

Alla fine puoi provarla davvero nel telefono a destra. Il pulsante **Ripristina dati** in alto riporta
tutto com'era.

## 1. Il bottone esiste solo per chi ha prestato
code: templates/loans/detail.html | {% if loan.i_lent and not loan.returned_at %} | {% endif %}
mark: id="return-button" ;; role="alert" hidden
flow: browser
on-browser: templates/loans/detail.html | {% if loan.i_lent and not loan.returned_at %} | {% endif %}
app: /loans/2
highlight: #return-button
login: fede

fede apre la macchina fotografica che ha prestato a giulia (`/loans/2`). Il server ha generato la
pagina con Jinja, e il bottone c'è perché `loan.i_lent` è vero e il prestito è ancora aperto.

Il bottone ha un `id` (`return-button`) per il JavaScript. Sotto c'è già il messaggio d'errore,
nascosto (`hidden`), con `role="alert"`. E poco più su, l'articolo porta il numero del prestito in
`data-loan-id="2"`.

:::orale
Step one: the detail template only renders the "Mark as returned" button for the lender of an open
loan. The article carries the loan id in a data attribute for the JavaScript.
:::

## 2. Il JavaScript ascolta il clic
code: static/js/return-loan.js | returnButton.addEventListener("click", async function () { | });
mark: returnButton.disabled = true; ;; await fetch("/loans/" + loan.dataset.loanId + "/return", {
flow: browser > js
on-browser: templates/loans/detail.html | id="return-button" | </button>
on-js: static/js/return-loan.js | returnButton.addEventListener("click", async function () { | returnButton.disabled = true;
app: /loans/2
highlight: #return-button
login: fede

Al caricamento della pagina, `return-loan.js` ha registrato un listener sul bottone. Al clic:

1. disattiva il bottone (niente doppi clic);
2. legge l'id dal DOM: `loan.dataset.loanId` → `"2"`;
3. manda `POST /loans/2/return` con `fetch`, chiedendo JSON, e **aspetta** con `await` senza bloccare
   la pagina.

:::orale
Step two: return-loan.js listens for the click, disables the button, reads the loan id from the data
attribute and sends a POST request with fetch, asking for JSON.
:::

## 3. Flask riceve: prima chi sei
code: app.py | @app.before_request | ).fetchone()
mark: session.get("user_id")
flow: js > flask > db
on-js: static/js/return-loan.js | const response = await fetch( | });
on-flask: app.py | @app.before_request | +1
on-db: app.py | def load_logged_in_user(): > g.user = get_db().execute( | ).fetchone()
app: /loans/2
login: fede

La richiesta arriva al server con il cookie di sessione. Prima ancora della rotta:

- `load_logged_in_user` legge `user_id` dalla sessione firmata e carica fede dal database in `g.user`;
- poi `@login_required` controlla che `g.user` non sia vuoto. Se la sessione fosse scaduta,
  risponderebbe con un JSON 401, perché la richiesta chiede JSON.

Flask ha già trovato la rotta: `/loans/<int:loan_id>/return` con metodo POST, `loan_id = 2`.

:::orale
Step three: before the route runs, load_logged_in_user reads the user id from the signed session
cookie and loads the user into g. login_required checks someone is logged in. Flask matched the URL
to the return_loan route with loan_id equal to 2.
:::

## 4. La rotta: permessi e UPDATE
code: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | return jsonify(ok=True, returned_at=returned_at)
mark: loan = get_visible_loan(loan_id) ;; if not loan["i_lent"]: ;; db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (returned_at, loan_id)) ;; db.commit()
flow: flask > python > db
on-flask: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | +2
on-python: app.py | def return_loan(loan_id): > loan = get_visible_loan(loan_id) | return jsonify(ok=False, error="Only the lender can do this."), 403
on-db: app.py | db.execute("UPDATE loans SET returned_at = ? WHERE id = ?" | db.commit()
app: /loans/2
login: fede

`return_loan`:

1. `get_visible_loan(2)`: carica il prestito con `LOAN_QUERY` (JOIN con i nomi) e controlla che fede
   possa vederlo, altrimenti 404;
2. controlla che fede sia **chi ha prestato**, altrimenti 403;
3. se è ancora aperto, scrive la data di adesso: `UPDATE loans SET returned_at = ? WHERE id = ?`
   con i segnaposto, poi `commit`;
4. risponde con `jsonify(ok=True, returned_at="2026-12-08T15:04:12")`.

:::orale
Step four: return_loan loads the loan through get_visible_loan, which also checks visibility, makes
sure the current user is the lender, runs a parameterised UPDATE that sets returned_at, commits, and
returns JSON.
:::

## 5. Nel database: una colonna cambia
code: schema.sql | CREATE TABLE loans | );
mark: returned_at   TEXT
flow: python > db
on-python: app.py | def return_loan(loan_id): > returned_at = datetime.now() | +1
on-db: schema.sql | returned_at   TEXT | +0
app: /loans/2
login: fede

Nel database cambia **una sola cella**: `returned_at` del prestito 2 passa da NULL a una data.

Tutto il resto dell'app lo vede subito, senza altro codice:
- la lista lo sposta nella cronologia "Given back" (`returned_at is not None`);
- il Wall non lo mostra più (`WHERE loans.returned_at IS NULL`);
- le statistiche contano un restituito in più (`COUNT(returned_at)`).

:::paradigma
**Una sola fonte di verità.** Non c'è un campo "status" da tenere allineato: lo stato si ricava sempre
da `returned_at` e `due_date`. Una modifica in un punto, effetti corretti ovunque.
:::

:::orale
Step five: in the database only one cell changes, returned_at goes from NULL to a date. The list, the
wall and the stats all derive their state from that column, so they are all correct without extra
code.
:::

## 6. La risposta torna al JavaScript
code: static/js/return-loan.js | // Trust the answer only if the server really says ok: true. | returnButton.hidden = true;
mark: const result = await response.json(); ;; if (!response.ok || !result.ok) { ;; loan.classList.add("is-returned", "just-returned");
flow: flask > js > browser
on-browser: static/js/return-loan.js | loan.classList.add("is-returned", "just-returned"); | returnButton.hidden = true;
on-js: static/js/return-loan.js | const result = await response.json(); | +3
on-flask: app.py | return jsonify(ok=True, returned_at=returned_at) | +0
app: /loans/2
login: fede

`await fetch(...)` finalmente restituisce la risposta. Il JavaScript:

1. legge il JSON con `await response.json()`;
2. si fida **solo** se il codice HTTP è ok **e** il server dice `ok: true`;
3. modifica il DOM: due classi sull'articolo, nasconde lo stato e il bottone, mostra il timbro
   togliendo `hidden`.

La pagina **non è stata ricaricata**: solo pochi byte di JSON sono andati e tornati.

:::orale
Step six: the JavaScript parses the JSON, trusts it only if both the HTTP status and the ok field are
true, then updates the DOM: it adds two classes, hides the button and the status and shows the stamp,
without reloading the page.
:::

## 7. Il CSS fa cadere il timbro
code: static/css/style.css | .just-returned .returned-stamp { | }
flow: browser
on-browser: static/css/style.css | .just-returned .returned-stamp { | }
app: /loans/2
highlight: .detail
login: fede

La classe `just-returned` appena aggiunta fa scattare la regola CSS
`.just-returned .returned-stamp { animation: stamp 260ms }`: il timbro "cade" sulla carta, da grande
e trasparente a normale e opaco (`@keyframes stamp`, sezione 18). E `.detail.is-returned` sbiadisce la
foto.

**Prova adesso**: premi "Mark as returned" nel telefono a destra. Poi passa alla modalità **Dal vivo**
(tasto 2): vedrai la richiesta `POST /loans/2/return` con la sua query `UPDATE`, la riga esatta che
l'ha eseguita e la risposta JSON. Per rifarlo, premi **Ripristina dati**.

:::orale
Step seven: the just-returned class triggers a CSS keyframe animation, and the stamp lands on the
card. One click went through HTML, JavaScript, Flask, Python, SQL and CSS.
:::
