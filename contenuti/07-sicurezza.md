# La sicurezza, tutta in un capitolo
area: tutti
summary: Password, SQL injection, XSS, CSRF, permessi, upload, chiave segreta, validazione doppia. Domanda quasi certa.

La guida al progetto mette "sicuro" tra i criteri della **qualità del codice** (p. 2). In Prestami ogni
difesa è piccola e si vede nel codice: qui sono raccolte in ordine, con il file e le righe, così si
possono elencare a memoria.

:::oltre
La sicurezza è nominata tra gli argomenti del corso ("cyber security", slide 00, p. 7-8) ma non ha
slide dedicate.
:::

## Le password: solo l'hash, con il sale
code: app.py | # We never store the password itself, only a salted hash. | db.commit()
mark: generate_password_hash(password)
app: /register
login: none

Nel database non c'è nessuna password, solo il suo **hash**: una "impronta" calcolata con una funzione
a senso unico. Dall'hash non si torna indietro alla password.

- `generate_password_hash` (della libreria Werkzeug, inclusa in Flask) usa l'algoritmo **scrypt**, lento
  apposta, per rendere costosi i tentativi a tappeto. Aggiunge un **sale** (*salt*), un valore casuale
  diverso per ogni utente: due persone con la stessa password hanno hash diversi.
- Al login, `check_password_hash` rifà il calcolo con lo stesso sale e confronta.

Anche chi rubasse il file del database non leggerebbe le password.

:::orale
We never store passwords, only salted hashes made with Werkzeug's generate_password_hash, which uses
scrypt. The random salt makes equal passwords produce different hashes. At login, check_password_hash
recomputes and compares.
:::

## SQL injection: i segnaposto
code: db.py | All queries in the project are plain SQL | (this prevents SQL injection).

Ogni query usa i segnaposto `?` e passa i valori a parte: il testo dell'utente non diventa mai parte
del comando SQL (vedi il passo "I punti di domanda" nel capitolo Database). Il commento in cima a
`db.py` lo dichiara come regola del progetto, e vale per **tutte** le query, senza eccezioni.

:::orale
All queries use question mark placeholders with separate parameters, so user input can never change
the SQL command. That is our protection against SQL injection.
:::

## XSS: Jinja e textContent
code: templates/loans/detail.html | {% if loan.note %} | {% if loan.note %}
app: /loans/2
login: fede

**XSS** (*cross-site scripting*) vuol dire riuscire a inserire del codice JavaScript in una pagina che
vedranno altri. Per esempio scrivere come nota di un prestito `<script>rubaCookie()</script>`.

- **Jinja fa l'escape automatico**: tutto quello che stampa con `{{ }}` viene trasformato in testo
  innocuo (`<` diventa `&lt;`). Qui la nota viene mostrata, non eseguita. Non usiamo mai il filtro
  `|safe`, che spegnerebbe questa protezione.
- **Nel JavaScript** scriviamo sempre con `textContent`, mai con `innerHTML`.

:::orale
Jinja escapes everything it prints by default, so a note containing a script tag is shown as text,
not executed, and we never use the safe filter. In JavaScript we always use textContent, never
innerHTML. That protects against XSS.
:::

## CSRF: il cookie SameSite e il logout in POST
code: app.py | # "Lax": the browser does not send our cookie | SESSION_COOKIE_SAMESITE="Lax",

**CSRF** (*cross-site request forgery*): un sito cattivo contiene un modulo nascosto che invia
`POST /friends/5/remove` a Prestami. Se il tuo browser allegasse il cookie di sessione, l'azione
partirebbe **a tuo nome**.

- `SameSite=Lax`: il browser **non manda** il nostro cookie quando la richiesta POST parte da un altro
  sito. Per Prestami, quella richiesta arriva senza nessun utente collegato e viene rifiutata.
- Ogni azione che modifica qualcosa è **POST** (anche il logout): le richieste GET, che `Lax` lascia
  passare quando segui un link, non cambiano mai niente.
- C'è un test: `test_session_cookie_is_same_site_lax`.

:::trappola
"Non serve un token CSRF?" Nei grandi framework si usa anche un token nel modulo. Per un'app come la
nostra, `SameSite=Lax` più la regola "solo POST modifica" bastano; il token si può aggiungere come
miglioramento futuro.
:::

:::orale
Against CSRF, the session cookie is SameSite Lax, so the browser does not send it with a POST coming
from another website. And every action that changes data, including logout, is a POST, never a GET.
:::

## I permessi: 404 e 403
code: app.py | def return_loan | return jsonify(ok=False, error="Only the lender can do this."), 403
mark: loan = get_visible_loan(loan_id) ;; if not loan["i_lent"]:
app: /loans/5
highlight: .detail
login: fede

Essere collegati non basta: ogni azione controlla **chi** sei rispetto a **quel** dato.

- `@login_required`: le pagine private sono solo per chi è collegato.
- `get_visible_loan`: un prestito lo vedono solo chi presta, chi riceve, o un amico di entrambi. Gli
  altri ricevono **404**, così non sanno nemmeno che esiste.
- `return_loan`: solo **chi ha prestato** chiude il prestito. Gli altri che lo vedono ricevono
  **403**. A destra: le cuffie che marco ha prestato a fede. fede le vede, ma non ha il bottone, e il
  server lo fermerebbe comunque.
- `validate_loan_form`: puoi prestare solo a un tuo amico (l'id viene ricontrollato sul server).

I controlli sono **sul server**: nascondere un bottone nell'HTML non è una protezione, è solo
interfaccia.

:::orale
Authorization is checked on the server for every action: login_required for private pages,
get_visible_loan returns 404 to anyone who should not know the loan exists, only the lender can mark
it as returned, others get 403, and you can only lend to your own friends.
:::

## I file caricati
code: images.py | extension = file_storage.filename.rsplit(".", 1)[-1].lower() | name = uuid.uuid4().hex
mark: if extension not in ALLOWED_EXTENSIONS: ;; image.load() ;; name = uuid.uuid4().hex

Un file caricato è il dato più pericoloso: potrebbe essere enorme, non essere un'immagine, o avere un
nome come `../../app.py`.

- **Dimensione**: `MAX_CONTENT_LENGTH` (8 MB) in `app.py`. Flask rifiuta prima ancora di leggerlo.
- **Estensione**: solo una lista di estensioni ammesse (*allowlist*).
- **Contenuto**: Pillow deve riuscire ad aprirlo come immagine. Un file `.jpg` che non è un'immagine
  viene rifiutato.
- **Nome**: non usiamo mai il nome scelto dall'utente. Il file viene risalvato con un nome casuale
  (`uuid4`), quindi nessuno può scegliere dove scrivere sul disco.
- Risalvare con Pillow cancella anche i metadati (posizione GPS).

:::orale
Uploads are limited to 8 megabytes, checked against an allowlist of extensions, opened with Pillow to
prove they are images, and saved again under a random uuid name, never the user's file name.
:::

## La chiave segreta e i limiti
code: app.py | SECRET_KEY=os.environ.get("PRESTAMI_SECRET", "dev-only-change-me"), | MAX_CONTENT_LENGTH=8 * 1024 * 1024,

- La `SECRET_KEY` firma il cookie di sessione. Chi la conosce può fabbricare un cookie da "utente 1".
  Per questo in produzione si legge da una **variabile d'ambiente** (`PRESTAMI_SECRET`), fuori dal
  codice; il valore scritto nel file è solo per lo sviluppo, e il nome stesso lo dice.
- **Limiti** ovunque: 8 MB per le foto, 999 oggetti, un milione di euro, 60 caratteri per il titolo,
  200 per la nota. Un numero enorme o un testo lunghissimo non possono rompere il server o la pagina:
  ricevono un messaggio d'errore.

:::orale
The secret key signs the session cookie, so in production it comes from an environment variable,
not from the code. We also limit every input: upload size, quantity, amount and text length.
:::

## Validare due volte: browser e server
code: templates/loans/new.html | static/js/loan-form.js shows only the fields | The server checks everything again

Ultima regola, che riassume tutte le altre: **il browser aiuta, il server decide**.

- Nel browser: attributi HTML (`required`, `min`, `max`, `pattern`, `maxlength`) e `checkForm()` in
  JavaScript. Servono per dare l'errore **subito**.
- Sul server: `validate_registration`, `validate_loan_form`, i controlli dei permessi, i vincoli del
  database. Servono perché **tutto quello che arriva dal browser si può falsificare**.
- Nel database: i `CHECK` e le chiavi esterne, l'ultima rete di sicurezza.

:::orale
We validate on three levels: the browser gives immediate feedback with HTML attributes and
JavaScript, the server validates everything again because the client can be bypassed, and the
database enforces CHECK constraints and foreign keys as the last safety net.
:::
