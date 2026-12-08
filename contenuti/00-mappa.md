# Prima di tutto: come è fatta Prestami
area: tutti
summary: Il giro di una richiesta, le cartelle, i linguaggi e come si avvia. Da sapere tutte e tre.

Prima di entrare nei file, serve la mappa. Alla fine di questo capitolo sai dire in due frasi
**come funziona una web app** e **dove sta ogni cosa** in Prestami: è la base di tutte le
risposte all'orale.

:::metafora
Prestami è un ristorante. Il **browser** è il cliente al tavolo, **Flask** è il cameriere che
prende l'ordine (la richiesta), **Python** è la cucina, **SQLite** è la dispensa, e **Jinja**
impiatta: mette i dati dentro l'HTML. Il piatto torna al tavolo e il browser lo mostra.
:::

## Il giro di una richiesta
code: app.py | Prestami - keep track | Run it with:
mark: Accounts ;; Loans ;; Friends ;; Wall ;; Errors
flow: browser > flask > python > db > jinja > browser
on-browser: templates/base.html | <a href="{{ url_for('loans_list') }}" | +3
on-flask: app.py | @app.route("/loans") | +2
on-python: app.py | def loans_list(): > loans = [describe_loan(row, today, me) for row in rows] | +2
on-db: app.py | def loans_list(): > rows = get_db().execute( | ).fetchall()
on-jinja: templates/loans/list.html | id="panel-lent" | </section>
app: /loans
login: fede

Ogni volta che tocchi qualcosa nell'app, il **browser** (il *client*) manda una **richiesta HTTP**
al **server**: "dammi la pagina `/loans`". Il server è il programma Python che abbiamo scritto con
**Flask**. Flask guarda l'indirizzo, trova la **funzione** che gli corrisponde (la *rotta*), la
esegue, e manda indietro una **risposta**: quasi sempre una pagina HTML, a volte un piccolo
messaggio JSON.

Guarda il palloncino rosso qui sopra: è proprio quel giro.

1. **Browser**: chiede `GET /loans`, portandosi dietro il *cookie di sessione* (chi sei).
2. **Flask**: la rotta `/loans` corrisponde alla funzione `loans_list()` in `app.py`.
3. **Python**: la funzione decide cosa serve (i prestiti dell'utente collegato).
4. **SQLite**: la funzione interroga il database con una query SQL.
5. **Jinja**: i dati entrano nel template `loans/list.html` e diventano HTML.
6. **Browser**: riceve l'HTML, scarica CSS e JavaScript da `static/`, e disegna la pagina.

Il commento in cima ad `app.py` (evidenziato a sinistra) elenca le **sezioni** del file: ogni area
dell'app ha la sua. È il primo posto dove guardare quando la prof chiede "dov'è la parte che fa X?".

:::paradigma
**Client-server, richiesta-risposta.** HTTP è *senza stato* (stateless): ogni richiesta è
indipendente, il server non "ricorda" niente tra una e l'altra. Per sapere chi sei usiamo un
**cookie di sessione** firmato, che il browser rimanda a ogni richiesta (lo vediamo nel capitolo
del server).
:::

:::corso
Lato client e lato server: slide JS 2 (08), p. 8-10. Il protocollo HTTP compare tra gli argomenti
del corso: slide 00, p. 8. La guida al progetto chiede "pagine statiche e dinamiche" e "un server che
gestisce diverse richieste HTTP" (project guide, p. 2).
:::

:::orale
Prestami is a client-server web application. The browser sends an HTTP request, Flask matches the
URL to a route function in app.py, the function reads the SQLite database, and Jinja renders an HTML
template that goes back to the browser. Static files like CSS and JavaScript are served from the
static folder.
:::

## Le cartelle: ognuna ha un compito
code: README.md | ## 4. Project structure | └── tests/
app: /loans

Il progetto è diviso per **responsabilità**: ogni file fa una cosa sola. È la cosa più importante da
saper raccontare, perché risponde a "come avete organizzato il codice?".

- **Dati**: `schema.sql` crea le tabelle, `db.py` apre e chiude la connessione, `seed.py` mette i
  dati di esempio.
- **Logica**: `loans.py` contiene le regole sui prestiti (stato, soldi, validazione del modulo,
  query del Wall). `images.py` gestisce le foto. Sono funzioni Python normali, senza Flask: si
  leggono e si testano da sole.
- **Server**: `app.py` contiene tutte le **rotte**, cioè cosa succede per ogni indirizzo.
- **Presentazione**: `templates/` sono le pagine HTML (con Jinja), `static/` contiene CSS,
  JavaScript, font, icone, texture e foto.
- **Test**: `tests/` controlla automaticamente che tutto funzioni (`pytest`).

:::paradigma
**Separazione delle responsabilità** (*separation of concerns*). Somiglia al modello **MVC**:
il *Model* sono `schema.sql`, `db.py` e `loans.py`; la *View* sono i template; il *Controller* sono
le funzioni-rotta in `app.py`. Flask non impone MVC: lo abbiamo scelto noi per tenere il codice
ordinato.
:::

:::trappola
"Perché `loans.py` non usa Flask?" Perché sono regole pure: ricevono dati e restituiscono dati.
Così si possono testare senza avviare il server e si riusano in più rotte.
:::

:::orale
We split the project by responsibility: schema.sql and db.py for the data, loans.py and images.py
for the business logic, app.py for the routes, templates for the HTML and static for CSS and
JavaScript. It is close to the MVC pattern: the database layer is the model, the templates are the
views and the route functions are the controllers.
:::

## Quattro linguaggi, due modi di pensare
code: schema.sql | CREATE TABLE friendships | );
app: /friends

In Prestami usiamo quattro linguaggi, e non ragionano tutti allo stesso modo.

- **HTML, CSS e SQL sono dichiarativi**: dici *cosa* vuoi, non *come* ottenerlo. Qui a sinistra,
  `CHECK (user_id <> friend_id)` dice "nessuno può essere amico di sé stesso": non scriviamo
  il controllo, ci pensa SQLite. Allo stesso modo in CSS scrivi `display: grid` e il browser
  calcola le posizioni.
- **Python è imperativo** (e un po' funzionale): scriviamo i passi uno dopo l'altro, e usiamo spesso
  le *list comprehension*, che trasformano una lista in un'altra.
- **JavaScript nel browser è a eventi** (*event-driven*): il codice non gira dall'alto in basso e
  basta, ma **aspetta** un evento (un clic, un tasto, la risposta del server) e allora reagisce.
  Con `fetch` è anche **asincrono**: parte una richiesta e il resto della pagina non si blocca.

:::paradigma
Dichiarativo (HTML, CSS, SQL) contro imperativo (Python). A eventi e asincrono (JavaScript con
`addEventListener` e `async`/`await`). Saper dire questa frase vale molto nel voto "conoscenza dei
contenuti del corso".
:::

:::orale
HTML, CSS and SQL are declarative: we describe the result, for example a CHECK constraint or a
grid layout, and the engine does the work. Python is imperative. JavaScript in the browser is
event-driven and, with fetch and async/await, asynchronous.
:::

## Come si avvia
code: README.md | ## 2. How to run it | Then open
app: /login
login: none

Per far partire il progetto vero (fuori da questa guida) bastano quattro comandi, scritti nel README:

1. `python3 -m venv .venv` crea un **ambiente virtuale**: una cartella con un Python e le sue
   librerie, solo per questo progetto.
2. `pip install -r requirements.txt` installa le librerie elencate: Flask, Pillow, pytest.
3. `flask --app app seed` crea il database e lo riempie con i dati di esempio (comando nostro,
   in `seed.py`).
4. `flask --app app run` avvia il server di sviluppo su `http://127.0.0.1:5000`.

`rembg` (lo scontorno delle foto) è **facoltativo**, in `requirements-optional.txt`: senza, l'app
funziona uguale e mostra la foto in una cornice bianca.

:::nota
Questa guida usa una **copia** del progetto (cartella `prestami/` di questa repository) e la avvia
con `python guida.py`, che monta l'app vera su `/` e la guida su `/guida`. L'app è identica.
:::

:::trappola
"Cos'è la cartella `instance`?" È dove Flask tiene i file della singola installazione, che non vanno
nel codice: qui c'è il database `prestami.sqlite`. Non si consegna e non si mette su git.
:::

:::orale
To run it: create a virtual environment, install requirements.txt, run "flask --app app seed" to
create the database with demo data, then "flask --app app run". Background removal with rembg is
optional: without it the app still works.
:::

## Chi ha fatto cosa, e come si valuta
code: README.md | ## 5. Team and roles | | Everyone |
app: /profile
login: fede

Il README dice che il codice è stato scritto **insieme, in presenza**, e che ognuna ha la
**responsabilità** di un'area: decide in quell'area e la sa spiegare nel dettaglio.

- **Dati e database**: `schema.sql`, le query in `loans.py`, `seed.py`.
- **Interfaccia ed esperienza**: `templates/`, `style.css`, accessibilità, responsive, texture.
- **Server e logica**: `app.py`, il JavaScript in `static/js/`, `images.py`, sicurezza, test.

Usa il filtro **"Tutte le aree"** in alto per vedere solo i capitoli della tua area, ma ricorda:
all'orale la prof può chiedere a chiunque una domanda generale. I capitoli "Tutto il gruppo" sono per
tutte e tre.

:::corso
Voto del progetto, max 30+1 (project guide, p. 2-3): qualità del codice 6, collaborazione 6,
presentazione 6, conoscenza dei contenuti del corso 6, innovazione 2, UX e interfaccia 2,
deployment e manutenzione 2. Progetto + orale pesano il 50% del voto del corso (slide 00, p. 11).
:::

:::orale
We wrote the code together, in person, but each of us was responsible for one area: one for the
database and the queries, one for the interface and the style sheet, one for the server, the
JavaScript and the tests.
:::
