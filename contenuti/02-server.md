# Il server: Flask, rotte e sessioni
area: server
summary: Come Flask trasforma un indirizzo in una funzione, GET e POST, login, sessione, permessi, JSON, errori.

Tutto il server sta in `app.py`, diviso in sei sezioni numerate. Ogni **rotta** è una funzione Python
preceduta da `@app.route(...)`: quando arriva una richiesta a quell'indirizzo, Flask la chiama e
manda al browser quello che la funzione restituisce.

:::oltre
Flask non è nelle slide: è richiesto dalla guida al progetto (p. 2). Nelle slide c'è solo la
differenza tra JavaScript lato client e lato server (slide 08, p. 8-10) e gli attributi `action` e
`method` dei form (slide 08, p. 27), che qui vedi dal lato del server.
:::

## Creare l'app e configurarla
code: app.py | app = Flask(__name__ | return app
mark: SECRET_KEY= ;; MAX_CONTENT_LENGTH= ;; SESSION_COOKIE_SAMESITE="Lax", ;; register_db(app)

- `Flask(__name__, instance_relative_config=True)` crea l'applicazione. `__name__` dice a Flask
  dove si trova il codice, così trova da solo `templates/` e `static/`.
- `app.config.from_mapping(...)` imposta la configurazione:
  - `SECRET_KEY` **firma** il cookie di sessione: senza la chiave nessuno può fabbricarne uno falso.
    Si legge da una variabile d'ambiente (`PRESTAMI_SECRET`); quella scritta nel codice vale solo
    in sviluppo.
  - `DATABASE` è il percorso del file SQLite, nella cartella `instance`.
  - `MAX_CONTENT_LENGTH` rifiuta richieste più grandi di 8 MB (Flask risponde 413).
  - `SESSION_COOKIE_SAMESITE="Lax"` protegge dal CSRF (capitolo Sicurezza).
- `register_db(app)` e `app.cli.add_command(seed_command)` aggiungono la chiusura del database e i
  comandi `init-db` e `seed`.
- `create_app()` serve ai **test**: restituisce la stessa app con impostazioni diverse (un database
  temporaneo).

:::orale
app.py creates the Flask app and its configuration: a secret key that signs the session cookie, the
path of the SQLite database, an 8 megabyte upload limit, and SameSite=Lax cookies against CSRF.
create_app lets the tests use the same app with a temporary database.
:::

## Una rotta: un indirizzo, una funzione
code: app.py | @app.route("/") | return redirect(url_for("login"))
mark: @app.route("/") ;; url_for("loans_list")
flow: browser > flask > python > browser
on-browser: app.py | def index(): > return redirect(url_for("loans_list")) | +1
on-flask: app.py | @app.route("/") | +1
on-python: app.py | def index(): > if g.user: | +1
app: /
login: fede

Questa è la rotta più semplice: la pagina iniziale `/`.

- `@app.route("/")` è un **decoratore**: registra la funzione `index` nella tabella delle rotte di
  Flask, collegata all'indirizzo `/`.
- `g.user` è l'utente collegato (lo prepara `load_logged_in_user`, tra due passi).
- `redirect(...)` non manda una pagina, ma una risposta **302** che dice al browser "vai invece a
  quest'altro indirizzo".
- `url_for("loans_list")` **costruisce** l'indirizzo partendo dal *nome della funzione*, non
  scrivendolo a mano. Se un giorno cambiamo `/loans` in `/prestiti`, tutti i link si aggiornano da
  soli.

:::paradigma
Il **decoratore** è una funzione che riceve una funzione e la "avvolge" o la registra. In Python si
scrive con `@` sopra la definizione. Qui `@app.route` registra, più avanti `@login_required` avvolge.
:::

:::orale
A route is a Python function registered with the app.route decorator. The home route redirects to
the loans page if you are logged in, otherwise to the login page. We build URLs with url_for and the
function name, never by hand.
:::

## GET e POST nella stessa rotta: la registrazione
code: app.py | @app.route("/register", methods=["GET", "POST"]) | return render_template("auth/register.html"
mark: if request.method == "POST": ;; request.form.get("username", "").strip() ;; generate_password_hash(password) ;; session["user_id"] = cursor.lastrowid ;; return redirect(url_for("loans_list"))
flow: browser > flask > python > db > browser
on-browser: templates/auth/register.html | <form method="post" | </form>
on-flask: app.py | @app.route("/register", methods=["GET", "POST"]) | +1
on-python: app.py | def register(): > if request.method == "POST": | errors = validate_registration(username, password, confirm)
on-db: app.py | def register(): > if not errors: | db.commit()
app: /register
highlight: form
login: none

La stessa funzione fa due lavori, a seconda del **metodo HTTP**:

- **GET** (apri la pagina): salta l'`if` e mostra il modulo vuoto con `render_template`.
- **POST** (premi "Create account"): il browser manda i campi del modulo; li leggiamo da
  `request.form`. `.get("username", "")` dà una stringa vuota se il campo manca, `.strip()` toglie
  gli spazi ai lati.

Poi, in ordine:

1. `validate_registration` controlla le regole e restituisce un dizionario di errori.
2. Se va bene, controlliamo che il nome non sia già preso (una query).
3. Se va ancora bene, `INSERT` del nuovo utente con la password **trasformata in hash**, e `commit`.
4. `session.clear()` e `session["user_id"] = ...`: l'utente è subito collegato.
5. `redirect`: dopo un POST riuscito mandiamo il browser su un'altra pagina.

Se ci sono errori, si arriva in fondo e si mostra di nuovo il modulo, con `errors` (un messaggio
sotto ogni campo sbagliato) e lo `username` già scritto.

:::paradigma
**Post/Redirect/Get (PRG).** Dopo un POST riuscito si risponde con un redirect, non con una pagina.
Così, se l'utente ricarica la pagina, il browser rifà un innocuo GET invece di rimandare il modulo
e creare un secondo account.
:::

:::corso
`method="get|post"` e `action` nei form: slide 08, p. 27. Qui vedi l'altra metà: il server che
riceve il POST.
:::

:::orale
The register route handles two HTTP methods. On GET it shows the empty form. On POST it reads
request.form, validates the fields, checks the username is free, stores the user with a hashed
password, logs them in through the session and redirects. That redirect after a successful POST is
the Post/Redirect/Get pattern, so reloading the page cannot submit the form twice.
:::

## Le regole della registrazione
code: app.py | def validate_registration | return errors
mark: if not 3 <= len(username) <= 20: ;; USERNAME_PATTERN.match(username)
app: /register
highlight: .field
login: none

La validazione è separata dalla rotta, in una funzione che riceve tre stringhe e restituisce un
dizionario `{campo: messaggio}`. Dizionario vuoto = tutto a posto.

- `3 <= len(username) <= 20`: Python permette i **confronti concatenati**, si legge come in
  matematica.
- `USERNAME_PATTERN` (definito poco sopra, riga `re.compile(r"^[A-Za-z0-9_]+$")`) è
  un'**espressione regolare**: dall'inizio (`^`) alla fine (`$`) solo lettere, cifre e underscore.
- `elif`: se la lunghezza è già sbagliata non controlliamo i caratteri, così l'utente vede un
  messaggio alla volta per campo.

Le stesse regole sono scritte anche nell'HTML del modulo (`minlength`, `maxlength`, `pattern`):
il browser avvisa subito, ma **il server controlla comunque**, perché il browser si può aggirare.

:::orale
validate_registration returns a dictionary of field errors. Usernames must be 3 to 20 characters,
checked with a chained comparison, and match a regular expression of letters, digits and
underscores. Passwords need at least 8 characters and must match the confirmation. The browser
checks the same rules, but the server always checks again.
:::

## Il login e la sessione
code: app.py | @app.route("/login", methods=["GET", "POST"]) | return render_template("auth/login.html"
mark: check_password_hash(user["password_hash"], password) ;; error = "Wrong username or password." ;; session.clear() ;; session["user_id"] = user["id"]
flow: browser > flask > python > db > browser
on-browser: templates/auth/login.html | <form method="post" | </form>
on-flask: app.py | @app.route("/login", methods=["GET", "POST"]) | +1
on-python: app.py | def login(): > # Same message for both cases | return redirect(url_for("loans_list"))
on-db: app.py | def login(): > user = get_db().execute( | ).fetchone()
app: /login
highlight: .auth-card
login: none

Il login cerca l'utente per nome e controlla la password.

- `check_password_hash(hash_salvato, password_scritta)` ricalcola l'hash della password scritta e lo
  confronta con quello salvato. La password vera non viene mai salvata né confrontata in chiaro.
- **Lo stesso messaggio** ("Wrong username or password.") sia se l'utente non esiste sia se la
  password è sbagliata: così nessuno può scoprire quali username esistono provando.
- `session` è un dizionario che Flask salva in un **cookie firmato** nel browser. Mettiamo dentro
  solo `user_id`. A ogni richiesta successiva il browser rimanda il cookie e Flask, con la
  `SECRET_KEY`, verifica che non sia stato modificato.
- `session.clear()` prima di scrivere: buttiamo qualunque sessione vecchia (contro la *session
  fixation*).

:::metafora
Il cookie di sessione è il braccialetto di un festival: te lo danno all'ingresso (login), lo mostri a
ogni bancarella (ogni richiesta), e ha un sigillo che non si può falsificare (la firma con la chiave
segreta).
:::

:::trappola
"Il cookie è criptato?" No, è **firmato**: il contenuto (`user_id`) si potrebbe leggere, ma non
modificare, perché la firma non tornerebbe. Per questo dentro mettiamo solo l'id, niente di segreto.
:::

:::oltre
Sessioni e cookie sono nominati tra gli argomenti del corso (slide 00, p. 8) ma non spiegati nelle
slide.
:::

:::orale
Login looks up the user and compares the password with check_password_hash. The error message is the
same for a wrong username and a wrong password, so nobody can guess which accounts exist. On success
we clear the session and store only the user id. Flask keeps the session in a cookie signed with the
secret key, so it cannot be tampered with.
:::

## Prima di ogni richiesta: chi c'è?
code: app.py | @app.before_request | ).fetchone()
mark: @app.before_request ;; session.get("user_id") ;; g.user = None
flow: browser > flask > db > python
on-browser: templates/base.html | <a href="{{ url_for('loans_list') }}" | +3
on-flask: app.py | @app.before_request | +1
on-python: app.py | def load_logged_in_user(): > user_id = session.get("user_id") | g.user = None
on-db: app.py | def load_logged_in_user(): > g.user = get_db().execute( | ).fetchone()

`@app.before_request` registra una funzione che Flask esegue **prima di ogni richiesta**, qualunque
rotta sia.

Legge `user_id` dalla sessione: se non c'è, `g.user = None`; se c'è, carica l'utente dal database e
lo mette in `g.user`. Da qui in poi **tutte** le rotte e **tutti** i template sanno chi è collegato
leggendo `g.user` (per esempio `base.html` mostra la barra in basso solo `{% if g.user %}`).

:::nota
In modalità **Dal vivo** lo vedi a ogni richiesta: la prima query è sempre
`SELECT * FROM users WHERE id = ?`, chiamata da `load_logged_in_user`.
:::

:::orale
load_logged_in_user runs before every request. It reads the user id from the session and loads the
user into g.user, or sets it to None. Every route and every template can then check who is logged in.
:::

## Il decoratore login_required
code: app.py | def login_required(view): | return wrapped_view
mark: @functools.wraps(view) ;; if g.user is None: ;; return jsonify(ok=False, error="Please log in again."), 401 ;; return view(*args, **kwargs)
flow: browser > flask > python > browser
on-browser: templates/base.html | <a href="{{ url_for('loans_list') }}" | +3
on-flask: app.py | @app.route("/loans") | +2
on-python: app.py | def wrapped_view(*args, **kwargs): | return view(*args, **kwargs)
app: /profile
login: fede

Molte pagine sono solo per utenti collegati. Invece di ripetere lo stesso `if` in ogni rotta, lo
scriviamo **una volta** in un decoratore e lo mettiamo sopra le rotte: `@login_required`.

Come funziona, riga per riga:

1. `login_required` riceve la funzione-rotta (`view`).
2. Dentro definisce una **nuova funzione**, `wrapped_view`, che fa il controllo e poi, se va bene,
   chiama la rotta originale con gli stessi argomenti (`*args, **kwargs`).
3. Restituisce la nuova funzione: Flask chiamerà quella al posto della rotta.

Se nessuno è collegato:
- se la richiesta viene dal nostro **JavaScript** (che chiede JSON), risponde con un errore JSON
  **401** chiaro, così `fetch` non scambia la pagina di login per un successo;
- altrimenti fa un **redirect** alla pagina di login.

`@functools.wraps(view)` copia il nome della funzione originale sulla nuova: senza, tutte le rotte si
chiamerebbero `wrapped_view` e Flask le confonderebbe.

:::paradigma
**Funzioni di ordine superiore e closure.** Una funzione che riceve una funzione e ne restituisce
un'altra è "di ordine superiore". `wrapped_view` "si ricorda" di `view` anche dopo che
`login_required` è finita: è una *closure*. È il modo pulito di non ripetere codice (principio
**DRY**, *Don't Repeat Yourself*).
:::

:::orale
login_required is a decorator: a function that takes a view and returns a wrapped version. The
wrapper checks g.user. If nobody is logged in it redirects to the login page, or returns a 401 JSON
error when our JavaScript asked for JSON. Otherwise it calls the original view. functools.wraps keeps
the original function name, which Flask uses as the endpoint name.
:::

## Logout solo con POST, e il profilo
code: app.py | @app.route("/logout", methods=["POST"]) | return render_template("profile.html")
mark: methods=["POST"] ;; session.clear() ;; @login_required
app: /profile
highlight: form
login: fede

- Il **logout** accetta solo `POST`: nel profilo è un `<form method="post">` con un bottone, non un
  link. Un link (GET) si potrebbe nascondere in un'immagine di un altro sito e farti uscire senza che
  tu lo voglia. In generale: **GET legge, POST modifica**.
- `session.clear()` cancella tutto dalla sessione: il browser ha ancora un cookie, ma vuoto.
- Il **profilo** è la rotta più corta: protetta da `@login_required`, mostra un template che legge
  `g.user` direttamente.

:::orale
Logout only accepts POST, so a simple link or an image on another website cannot log you out: GET
requests should never change anything. It clears the session. The profile page is protected by
login_required and reads the user from g.
:::

## La lista dei prestiti
code: app.py | @app.route("/loans") | history=[loan for loan in loans > )
mark: LOAN_QUERY + " WHERE loans.lender_id = ? OR loans.borrower_id = ?" ;; loans = [describe_loan(row, today, me) for row in rows] ;; lent=sort_open_loans(
flow: browser > flask > python > db > jinja > browser
on-browser: templates/base.html | <a href="{{ url_for('loans_list') }}" | +3
on-flask: app.py | @app.route("/loans") | +2
on-python: app.py | def loans_list(): > loans = [describe_loan(row, today, me) for row in rows] | +2
on-db: app.py | def loans_list(): > rows = get_db().execute( | ).fetchall()
on-jinja: templates/loans/list.html | id="panel-lent" | </section>
app: /loans
highlight: .segments
login: fede

La pagina principale. Il lavoro è diviso in tre fasi chiare:

1. **Leggere**: una sola query prende tutti i prestiti in cui sono chi presta *o* chi riceve, dal più
   recente.
2. **Preparare**: `describe_loan` trasforma ogni riga in un dizionario con tutto quello che serve al
   template (stato, frase, nome dell'altra persona…).
3. **Dividere**: con delle *list comprehension* separiamo i prestiti aperti in "I lent" e
   "I borrowed" (ordinati con i ritardi in cima) e quelli chiusi nella cronologia.

`render_template("loans/list.html", lent=..., borrowed=..., history=...)` passa le tre liste al
template come variabili. `active_tab="loans"` dice alla barra in basso quale scheda evidenziare.

:::paradigma
La **list comprehension** `[loan for loan in loans if loan["i_lent"]]` costruisce una nuova lista
filtrando un'altra: è uno stile **funzionale** (trasformare dati invece di modificarli), compatto e
leggibile.
:::

:::orale
loans_list runs one query for all my loans, as lender or borrower. describe_loan turns each row into
a dictionary for the template, then list comprehensions split the open loans into lent and borrowed,
sorted with late ones first, and the returned ones into the history. render_template passes the
three lists to the Jinja template.
:::

## Nuovo prestito: un modulo con una foto
code: app.py | @app.route("/loans/new", methods=["GET", "POST"]) | errors=errors, today=date.today().isoformat())
mark: validate_loan_form(request.form, friend_ids, date.today()) ;; upload = request.files.get("photo") ;; save_photo(upload, app.config["UPLOAD_FOLDER"]) ;; except PhotoError as problem: ;; values = request.form
flow: browser > flask > python > db > browser
on-browser: templates/loans/new.html | <form method="post" action="{{ url_for('new_loan') }}" | id="loan-form" novalidate>
on-flask: app.py | @app.route("/loans/new", methods=["GET", "POST"]) | +2
on-python: app.py | def new_loan(): > values, errors = validate_loan_form( | errors["photo"] = str(problem)
on-db: app.py | def new_loan(): > db = get_db() | db.commit()
app: /loans/new
highlight: #loan-form
login: fede

Stesso schema della registrazione (GET mostra, POST salva), con due novità.

- **Validazione in un altro file**: `validate_loan_form` (in `loans.py`) riceve il modulo, gli id
  dei miei amici e la data di oggi, e restituisce i valori puliti e gli errori. La rotta resta corta.
- **Il file**: il modulo ha `enctype="multipart/form-data"`, così il browser può mandare un file. I
  campi di testo arrivano in `request.form`, la foto in `request.files`. `save_photo` la controlla,
  la rimpicciolisce, la scontorna se può e restituisce il nome del file. Se la foto non va bene
  solleva una `PhotoError`, che noi catturiamo con `try`/`except` e trasformiamo in un errore sotto il
  campo.

Se ci sono errori, `values = request.form`: il modulo viene rimostrato **con quello che l'utente
aveva scritto**, così corregge solo il campo sbagliato.

:::orale
new_loan follows the same GET and POST pattern. The form is multipart, so text fields arrive in
request.form and the photo in request.files. Validation lives in loans.py. save_photo checks and
stores the picture and raises PhotoError for a bad file, which we show under the field. On errors
the form is shown again with what the user typed.
:::

## Chi può vedere un prestito
code: app.py | def get_visible_loan | return describe_loan(row, date.today(), me)
mark: abort(404) ;; is_mine = me in (row["lender_id"], row["borrower_id"]) ;; between_friends =
app: /loans/6?back=wall
highlight: .detail-person
login: fede

Questa funzione è il **controllo dei permessi** dei prestiti, usato sia per vedere un prestito sia
per segnarlo come restituito.

Posso vedere un prestito se:
- sono chi presta o chi riceve (`is_mine`), **oppure**
- chi presta e chi riceve sono **entrambi** miei amici (`between_friends`): è la stessa regola del
  Wall, perché dal Wall si può aprire il biglietto.

Chiunque altro riceve **404 "non trovato"**, non 403 "vietato". È voluto: con 403 uno sconosciuto
capirebbe che il prestito numero 7 *esiste*, anche se non può vederlo. Con 404 non impara niente.

A destra vedi il prestito 6 (il trapano di sara a marco): fede lo può aprire perché sara e marco sono
entrambi suoi amici.

:::trappola
"Un utente può vedere i prestiti degli altri cambiando il numero nell'indirizzo?" No: ogni rotta che
riceve un id passa da `get_visible_loan`, che controlla chi sei sul server. Cambiare l'URL porta a una
pagina 404.
:::

:::orale
get_visible_loan is our authorization check. I can see a loan if I am the lender or the borrower, or
if both people are my friends, the same rule as the Wall of Shame. Anyone else gets 404 instead of
403, so they cannot even learn that the loan exists.
:::

## Indirizzi con parametri: il dettaglio di un prestito
code: app.py | @app.route("/loans/<int:loan_id>") | active_tab="wall" if from_wall else "loans")
mark: <int:loan_id> ;; request.args.get("back") == "wall"
flow: browser > flask > python > db > jinja > browser
on-browser: templates/_loan_row.html | url_for('loan_detail', loan_id=loan.id) | +0
on-flask: app.py | @app.route("/loans/<int:loan_id>") | +2
on-python: app.py | def get_visible_loan(loan_id): > me = g.user["id"] | return describe_loan(row, date.today(), me)
on-db: app.py | def get_visible_loan(loan_id): > row = get_db().execute(LOAN_QUERY | +0
on-jinja: templates/loans/detail.html | <article class="detail paper | <h1 class="detail-title">
app: /loans/1
highlight: .detail
login: fede

- `/loans/<int:loan_id>` è una rotta **con un parametro**: `/loans/1`, `/loans/2`, … arrivano tutte
  qui. `int:` è un *convertitore*: Flask accetta solo numeri (`/loans/abc` dà 404 da solo) e passa
  `loan_id` alla funzione già come intero.
- `request.args` contiene la **query string**, la parte dopo il `?`. Dal Wall i biglietti portano a
  `/loans/6?back=wall`: così la freccia "indietro" torna al Wall invece che alla lista, e nella barra
  in basso resta evidenziata la scheda Wall.

:::orale
The detail route has a URL parameter with the int converter, so Flask only accepts numbers and passes
loan_id as an integer. request.args reads the query string: when the page is opened from the wall,
back=wall makes the back link return to the wall.
:::

## Una rotta che risponde in JSON
code: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | return jsonify(ok=True, returned_at=returned_at)
mark: if not loan["i_lent"]: ;; if loan["returned_at"] is None: ;; UPDATE loans SET returned_at = ? WHERE id = ? ;; return jsonify(ok=True, returned_at=returned_at)
flow: browser > js > flask > python > db > js > browser
on-browser: templates/loans/detail.html | id="return-button" | </button>
on-js: static/js/return-loan.js | const response = await fetch( | });
on-flask: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | +2
on-python: app.py | def return_loan(loan_id): > loan = get_visible_loan(loan_id) | return jsonify(ok=False, error="Only the lender can do this."), 403
on-db: app.py | db.execute("UPDATE loans SET returned_at = ? WHERE id = ?" | db.commit()
app: /loans/2
highlight: #return-button
login: fede

"Mark as returned" non ricarica la pagina: lo chiama il JavaScript con `fetch`, quindi la rotta non
risponde con HTML ma con **JSON**, un piccolo testo strutturato: `{"ok": true, "returned_at": "…"}`.

- Prima i permessi: `get_visible_loan` (404 agli sconosciuti), poi solo **chi ha prestato** può
  chiudere il prestito. Chi l'ha ricevuto lo vede, ma riceve **403**: lo conosce, ma non ha il
  permesso.
- `UPDATE loans SET returned_at = ?`: chiudere un prestito vuol dire scrivere la data di restituzione.
- È **idempotente**: se il prestito è già chiuso non scriviamo niente e restituiamo la data di prima.
  Premere due volte (o due persone insieme) non cambia il risultato.
- `jsonify(...)` crea la risposta JSON con l'intestazione giusta (`Content-Type: application/json`).

:::trappola
"Qui 403, prima 404: perché?" 404 a chi non deve sapere che il prestito esiste (uno sconosciuto). 403
a chi lo può vedere ma non può fare quell'azione (chi ha ricevuto il prestito, o un amico di entrambi
dal Wall).
:::

:::orale
return_loan is called by JavaScript with fetch and answers with JSON. Strangers get 404 from
get_visible_loan, and only the lender may close the loan: the borrower gets 403. Closing a loan means
setting returned_at with an UPDATE. It is idempotent: if the loan is already returned we keep the
first date.
:::

## La pagina Amici e l'aggiunta di un amico
code: app.py | @app.route("/friends") | return jsonify(ok=True, is_friend=True)
mark: if person["id"] not in friend_ids ;; if user_id == g.user["id"]: ;; abort(404)
flow: browser > js > flask > db > js > browser
on-browser: templates/friends.html | {% macro person_row(person, is_friend) %} | {% endmacro %}
on-js: static/js/friends.js | const response = await fetch( | const result = await response.json();
on-flask: app.py | @app.route("/friends/<int:user_id>/add", methods=["POST"]) | +2
on-db: app.py | def add_friend(user_id): > db.execute("INSERT OR IGNORE | db.commit()
app: /friends
highlight: .people
login: fede

- `friends_list` prepara due liste: i miei amici (`get_friends`) e **tutti gli altri**, cioè tutti gli
  utenti tranne me (`id <> ?`) che non sono già amici. Il filtro "non già amici" è una list
  comprehension in Python.
- `add_friend` è chiamata da `friends.js` con `fetch` e risponde in JSON. Tre controlli prima di
  scrivere: non puoi aggiungere te stesso (**400**, richiesta sbagliata), l'utente deve esistere
  (**404**), e le due righe si scrivono con `INSERT OR IGNORE` (capitolo Database).

:::orale
friends_list shows my friends and everybody else who is not a friend yet. add_friend is a JSON route
called by fetch: it refuses yourself with 400, unknown users with 404, then inserts the friendship in
both directions.
:::

## Le pagine di errore
code: app.py | @app.errorhandler(404) | ), 413
mark: @app.errorhandler(404) ;; return render_template("404.html"), 404 ;; @app.errorhandler(413)
app: /loans/9999
highlight: .empty-state
login: fede

`@app.errorhandler(codice)` sostituisce la pagina di errore standard di Flask con una nostra.

- **404**: un indirizzo che non esiste, o un prestito che non puoi vedere, mostra la pagina
  "Lost, like that umbrella." nello stile dell'app. Nota il `, 404` dopo il template: la pagina è
  bella, ma il **codice di stato** resta 404, così browser e motori di ricerca sanno che è un errore.
- **413** (*Payload Too Large*): la foto supera gli 8 MB di `MAX_CONTENT_LENGTH`. Invece di una
  pagina d'errore, rimostriamo il modulo "New loan" con il messaggio sotto la foto.

A destra: `/loans/9999` non esiste.

:::corso
I codici di stato HTTP non sono nelle slide. Da sapere: 200 OK, 302 redirect, 400 richiesta
sbagliata, 401 non autenticato, 403 vietato, 404 non trovato, 413 troppo grande, 500 errore del server.
:::

:::orale
errorhandler replaces Flask's default error pages. Our 404 page keeps the app's style but still
returns status 404. For 413, when the photo is larger than the 8 megabyte limit, we show the new loan
form again with an error under the photo field.
:::
