# I dati: il database SQLite
area: dati
summary: Le tre tabelle, i vincoli, la connessione, le query con JOIN e GROUP BY, i dati di esempio.

Tutto quello che Prestami ricorda (utenti, amicizie, prestiti) sta in **un solo file**:
`instance/prestami.sqlite`. **SQLite** è un database relazionale che non ha bisogno di un server a
parte: Python lo legge con il modulo `sqlite3`, già incluso. Parliamo con il database in **SQL
puro**, senza ORM: ogni query è scritta a mano ed è visibile nel codice.

:::metafora
Il database è un archivio con tre schedari: **users** (le persone), **friendships** (chi è amico di
chi), **loans** (i prestiti). Ogni scheda ha un numero (`id`) e le schede si citano a vicenda con
quel numero: un prestito dice "prestato dal numero 1 al numero 3".
:::

:::oltre
SQL e SQLite non sono nelle slide (sono solo nominati tra gli argomenti, slide 00 p. 8, e nella guida
al progetto p. 2). Proprio per questo all'orale è facile che la prof chieda di spiegare una query:
questo capitolo è da sapere bene.
:::

## Lo schema: un file che crea tutto
code: schema.sql | -- Prestami database schema. | DROP TABLE IF EXISTS users;
mark: DROP TABLE IF EXISTS loans;

`schema.sql` descrive **tutte le tabelle**. Si esegue con il comando `flask --app app init-db`
(o `seed`, che poi aggiunge i dati di esempio).

Le prime righe cancellano le tabelle se esistono già, così si riparte da zero. L'ordine conta:
prima `loans`, poi `friendships`, poi `users`. Le prime due **puntano** a `users` con delle chiavi
esterne (*foreign key*): cancellare prima `users` lascerebbe dei riferimenti verso il nulla.

:::paradigma
SQL è **dichiarativo**: `CREATE TABLE` descrive com'è fatta la tabella e quali regole deve
rispettare, non come salvarla su disco.
:::

:::orale
schema.sql defines the three tables of the app: users, friendships and loans. It first drops the old
tables, in the opposite order of their foreign keys, then creates them again. We run it with our
init-db or seed command.
:::

## La tabella users
code: schema.sql | CREATE TABLE users | );
mark: PRIMARY KEY AUTOINCREMENT ;; UNIQUE COLLATE NOCASE ;; password_hash ;; DEFAULT CURRENT_TIMESTAMP
app: /friends
login: fede

Una riga per ogni persona registrata.

- `id INTEGER PRIMARY KEY AUTOINCREMENT`: la **chiave primaria**, un numero unico che SQLite assegna
  da solo (1, 2, 3, …). `AUTOINCREMENT` garantisce che un numero non venga mai riusato.
- `username TEXT NOT NULL UNIQUE COLLATE NOCASE`: obbligatorio, unico, e **senza distinzione tra
  maiuscole e minuscole**: "Marco" e "marco" sono lo stesso nome, quindi il secondo non può
  registrarsi. Lo controlla il database stesso, anche se il codice Python se ne dimenticasse.
- `password_hash`: **non salviamo mai la password**, solo il suo *hash* (vedi capitolo Sicurezza).
- `created_at ... DEFAULT CURRENT_TIMESTAMP`: se non lo passiamo, SQLite scrive data e ora attuali.
  Il profilo lo mostra come "On Prestami since…".

:::trappola
"Perché le date sono `TEXT`?" SQLite non ha un tipo data vero: le salviamo come testo nel formato
ISO `AAAA-MM-GG`. In questo formato l'ordine alfabetico **coincide** con l'ordine cronologico, quindi
`ORDER BY` e i confronti `<` funzionano.
:::

:::orale
The users table has an auto-increment primary key, a unique username with COLLATE NOCASE, so
"Marco" and "marco" are the same user, the password hash (never the password itself) and a creation
date filled by a default value.
:::

## La tabella friendships: amicizie doppie
code: schema.sql | CREATE TABLE friendships | );
mark: REFERENCES users (id) ON DELETE CASCADE ;; PRIMARY KEY (user_id, friend_id) ;; CHECK (user_id <> friend_id)
app: /friends
highlight: #friends-list
login: fede

Un'amicizia collega due utenti: è una relazione **molti-a-molti** di `users` con sé stessa, quindi
serve una tabella in mezzo (una *tabella ponte*, o *join table*).

- `user_id` e `friend_id` sono **chiavi esterne**: `REFERENCES users (id)` vuol dire che devono
  essere id che esistono davvero in `users`.
- `ON DELETE CASCADE`: se un utente venisse cancellato, le sue amicizie sparirebbero con lui.
- `PRIMARY KEY (user_id, friend_id)`: chiave primaria **composta**. La stessa coppia non può
  comparire due volte: l'amicizia non si duplica.
- `CHECK (user_id <> friend_id)`: nessuno può essere amico di sé stesso.

**La scelta importante**: ogni amicizia è salvata **due volte**, A→B e B→A. Così la domanda "chi sono
i miei amici?" è sempre una query semplice (`WHERE user_id = ?`), invece di dover cercare in tutte e
due le colonne. Il prezzo: quando aggiungiamo o togliamo un amico scriviamo due righe (lo vedi in
`add_friend` e `remove_friend`).

:::trappola
"Così non avete dati duplicati?" Sì, di proposito: è una piccola **denormalizzazione** che rende
le letture più semplici. La coerenza è garantita perché le due righe si scrivono e si cancellano
sempre insieme, nella stessa transazione (un solo `commit`).
:::

:::orale
Friendship is a many-to-many relationship between users, so we use a join table with a composite
primary key. We store each friendship twice, A to B and B to A, so finding my friends is always a
simple query. A CHECK constraint prevents being friends with yourself.
:::

## La tabella loans: chi presta e a chi
code: schema.sql | CREATE TABLE loans | returned_at   TEXT
mark: lender_id ;; borrower_id ;; borrower_name ;; amount_cents ;; returned_at
app: /loans
highlight: .loan-list
login: fede

Una riga per ogni prestito. Le colonne raccontano tutto il prestito.

- **Chi presta**: `lender_id`, sempre un utente registrato (`NOT NULL`, chiave esterna).
- **Chi ha la cosa**: *o* un utente registrato (`borrower_id`) *o* solo un nome scritto a mano
  (`borrower_name`, per esempio "Grandma"), per chi non ha l'account.
- **Cosa**: `category` è `'object'` o `'money'`. Gli oggetti hanno `quantity`, i soldi
  `amount_cents`. `title` è il nome dell'oggetto o il motivo del prestito di soldi.
- **Foto**: `photo` è solo il **nome del file** in `static/uploads` (le immagini non stanno nel
  database), `photo_cut_out` dice se lo sfondo è stato tolto (0 o 1: SQLite non ha booleani).
- **Quando**: `due_date` è la scadenza (può mancare), `created_at` la data del prestito,
  `returned_at` resta **NULL finché il prestito è aperto**. "Restituito" vuol dire semplicemente
  "`returned_at` non è NULL".

:::paradigma
Lo **stato** del prestito (in tempo, in scadenza, in ritardo) **non è salvato**: si calcola ogni
volta da `due_date` e dalla data di oggi (`loan_status` in `loans.py`). Un dato derivato salvato
diventerebbe falso il giorno dopo.
:::

:::orale
Each loan has a lender, who is always a registered user, and a borrower, who is either a user,
through borrower_id, or just a typed name. Objects have a quantity, money has an amount in cents.
returned_at stays NULL while the loan is open, and the status is never stored: we compute it from
the due date every time.
:::

## I vincoli CHECK: regole che il database fa rispettare
code: schema.sql | CHECK (category IN ('object', 'money')) | CHECK (category <> 'money' OR amount_cents IS NOT NULL)
mark: CHECK ((borrower_id IS NULL) <> (borrower_name IS NULL))

Queste sei righe sono **regole** che SQLite controlla a ogni `INSERT` e `UPDATE`. Se una riga le viola,
il database la rifiuta con un errore. Sono la nostra ultima rete di sicurezza: anche con un bug in
Python, nel database non può entrare un prestito senza senso.

- `category IN ('object', 'money')`: solo due categorie possibili.
- `(borrower_id IS NULL) <> (borrower_name IS NULL)`: è un **o-esclusivo** (XOR). Le due condizioni
  devono essere diverse: esattamente uno dei due campi è pieno. Mai tutti e due, mai nessuno.
- `quantity IS NULL OR quantity >= 1` e `amount_cents ... > 0`: niente quantità zero o importi
  negativi.
- Le ultime due collegano la categoria al campo giusto: un oggetto **deve** avere una quantità, i
  soldi **devono** avere un importo. Si leggono come "*se* è un oggetto, *allora* ha la quantità"
  (in logica: `non A oppure B`).

:::trappola
"Perché i soldi in centesimi?" I numeri decimali (`float`) non sono esatti: in Python
`0.1 + 0.2` fa `0.30000000000000004`. Con gli interi in centesimi (12,50 € = `1250`) i conti sono
sempre esatti. È la regola usata da banche e sistemi di pagamento.
:::

:::orale
The CHECK constraints are rules enforced by SQLite itself. The most interesting one is an exclusive
or: either borrower_id or borrower_name must be set, never both and never neither. Others make sure
an object has a quantity and money has a positive amount, stored in cents to avoid floating point
errors.
:::

## La connessione: una per ogni richiesta
code: db.py | def get_db | db.close()
mark: if "db" not in g: ;; sqlite3.Row ;; PRAGMA foreign_keys = ON ;; g.pop("db", None)

`get_db()` è la funzione che **tutto** il progetto usa per parlare con il database.

- `g` è un oggetto di Flask che vive **per una sola richiesta**. La prima volta che una richiesta
  chiama `get_db()`, apriamo la connessione e la mettiamo in `g.db`; le chiamate successive nella
  stessa richiesta riusano quella. Una richiesta, una connessione.
- `row_factory = sqlite3.Row`: le righe si usano come dizionari, `row["username"]` invece di
  `row[1]`. Il codice è più leggibile e non si rompe se cambia l'ordine delle colonne.
- `PRAGMA foreign_keys = ON`: SQLite, per compatibilità col passato, **ignora** le chiavi esterne se
  non lo chiedi esplicitamente. Senza questa riga `REFERENCES` e `ON DELETE CASCADE` non farebbero
  niente.
- `close_db()` chiude la connessione alla fine della richiesta. Flask la chiama da solo perché la
  registriamo con `teardown_appcontext` (prossimo passo).

:::paradigma
È un'**inizializzazione pigra** (*lazy*): la connessione si apre solo se serve, e una sola volta.
:::

:::orale
get_db opens one SQLite connection per request and stores it in Flask's g object, so every function
in the same request reuses it. We set row_factory to sqlite3.Row to read columns by name, and we
switch on foreign keys, which SQLite ignores by default. close_db closes it at the end of the
request.
:::

## Creare il database da terminale
code: db.py | def init_db(): | app.cli.add_command(init_db_command)
mark: executescript ;; @click.command("init-db") ;; app.teardown_appcontext(close_db)

- `init_db()` legge `schema.sql` (con `open_resource`, che lo cerca nella cartella dell'app) e lo
  esegue tutto con `executescript`, che accetta più istruzioni SQL insieme.
- `@click.command("init-db")` trasforma la funzione in un **comando da terminale**:
  `flask --app app init-db`. Click è la libreria che Flask usa per i comandi.
- `register_db(app)` collega tutto all'app: chiusura automatica della connessione e nuovo comando.
  È chiamata una volta sola, in `app.py`.

:::orale
init_db runs schema.sql with executescript. We expose it as a terminal command with Click, so
"flask --app app init-db" creates an empty database. register_db attaches close_db to the end of
every request and adds the command to the app.
:::

## I punti di domanda: niente SQL injection
code: app.py | def login( > username = request.form.get("username", "").strip() | ).fetchone()
mark: (username,)
app: /login
highlight: form
login: none

In **ogni** query del progetto i valori scritti dall'utente non vengono mai incollati nel testo
SQL. Al loro posto c'è un `?`, e il valore viene passato **a parte**, in una tupla:
`(username,)` (la virgola serve: è una tupla di un elemento).

Così SQLite riceve il comando e i dati separati, e un dato resta sempre un dato. Se qualcuno scrive
come username `' OR '1'='1`, SQLite cerca un utente che si chiama proprio così, e non lo trova.

Il modo **sbagliato**, che non usiamo mai:

```
db.execute(f"SELECT * FROM users WHERE username = '{username}'")
```

Qui il testo dell'utente diventa parte del comando SQL, e può cambiarne il significato: è la **SQL
injection**.

:::trappola
"Avete usato un ORM?" No: SQL puro, con *query parametrizzate*. Così ogni query si vede nel codice e
la sappiamo spiegare.
:::

:::orale
Every query uses question mark placeholders and passes the values separately as a tuple. SQLite
never mixes user input into the SQL text, so a malicious username cannot change the query. This
prevents SQL injection.
:::

## JOIN e LEFT JOIN: il prestito con i nomi
code: app.py | LOAN_QUERY = ( | )
mark: JOIN users AS lender ON lender.id = loans.lender_id ;; LEFT JOIN users AS borrower
app: /loans
highlight: .loan-list
login: fede

Nella tabella `loans` ci sono solo **numeri** (`lender_id`, `borrower_id`), ma la pagina deve
mostrare i **nomi**. Li prendiamo da `users` con un **JOIN**: per ogni prestito, SQLite cerca
l'utente con quell'id e aggiunge le sue colonne alla riga.

- `users AS lender` e `users AS borrower`: la stessa tabella usata **due volte** con due nomi
  diversi (*alias*), uno per ogni ruolo.
- `JOIN` (cioè *inner join*) per chi presta: c'è sempre.
- `LEFT JOIN` per chi riceve: se il prestito è a "Grandma", che non ha account, `borrower_id` è
  NULL. Un JOIN normale **scarterebbe** quel prestito; il LEFT JOIN lo tiene e mette NULL in
  `borrower_username`.
- `lender.username AS lender_username`: rinominiamo le colonne, altrimenti avremmo due `username`.

`LOAN_QUERY` è scritto una volta sola e riusato: le rotte aggiungono in fondo solo il `WHERE`
(`LOAN_QUERY + " WHERE loans.id = ?"`).

:::orale
loans only stores user ids, so we join the users table twice, with the aliases lender and borrower,
to get both names. The borrower uses a LEFT JOIN because a loan can go to someone without an
account: an inner join would drop those loans.
:::

## La query del Wall of Shame
code: loans.py | def wall_loans | ).fetchall()
mark: WHERE loans.returned_at IS NULL ;; AND loans.due_date < ? ;; IN (SELECT friend_id FROM friendships WHERE user_id = ?)
app: /wall
highlight: .wall-grid
login: fede

Il Wall mostra i prestiti **in ritardo** che mi riguardano. La query ha tre condizioni unite da
`AND`:

1. `returned_at IS NULL`: il prestito è ancora aperto (con NULL si usa `IS`, non `=`).
2. `due_date < ?`: la scadenza è prima di oggi. Il `?` riceve `today.isoformat()`: confrontare
   due testi `AAAA-MM-GG` funziona proprio perché sono in formato ISO.
3. La **regola della privacy**: io sono chi presta o chi riceve, *oppure* chi presta e chi riceve
   sono **entrambi** miei amici. Per "è mio amico" usiamo una **sottoquery**:
   `IN (SELECT friend_id FROM friendships WHERE user_id = ?)` è la lista degli id dei miei amici.

Il prestito di un mio amico a uno sconosciuto **non** compare: resta privato. È la stessa regola
che la rotta del dettaglio usa per decidere chi può aprire un prestito (`get_visible_loan`).

:::trappola
"Perché cinque `?` per un solo utente?" Perché il valore compare in cinque punti della query, e i
parametri si passano nell'ordine in cui compaiono i `?`: la data, poi quattro volte il mio id.
:::

:::orale
The wall query selects open loans whose due date is before today, where I am the lender or the
borrower, or where both people are my friends. Friendship is checked with a subquery that returns
the ids of my friends. A friend's loan to a stranger stays private.
:::

## Dal risultato della query ai dati della pagina
code: loans.py | items = [] | return sorted(items
mark: item["tilt"] = (row["id"] * 7) % 9 - 4 ;; reverse=True
app: /wall
highlight: .wall-note
login: fede

Dopo la query, Python prepara ogni riga per il template:

- `dict(row)` copia la riga in un dizionario modificabile.
- `borrower_display` sceglie il nome giusto: lo username se c'è, altrimenti il nome scritto a mano
  (`or` restituisce il primo valore "vero").
- `days_late` è calcolato, non salvato.
- `tilt` è la **rotazione** del biglietto appeso al muro, da -4 a +4 gradi. Viene dall'id con un
  calcolo fisso (`(id * 7) % 9 - 4`), non da un numero casuale: così ogni biglietto ha **sempre lo
  stesso angolo**, e la pagina non "balla" a ogni visita. Il template lo passa al CSS come variabile
  `--tilt`.
- Alla fine ordiniamo per ritardo, il più grave per primo (`reverse=True`).

:::orale
After the query, Python turns each row into a dictionary and adds what the template needs: the
borrower's display name, the days late and a small rotation for the note. The rotation comes from
the loan id, so each note always hangs at the same angle. The list is sorted by days late.
:::

## Le statistiche: COUNT e GROUP BY
code: loans.py | def my_stats | "most_reliable": best["username"] if best else None, > }
mark: COUNT(*) AS lent_total, COUNT(returned_at) AS returned_total ;; GROUP BY loans.borrower_id ;; LIMIT 1
app: /wall
highlight: .wall-sign
login: fede

Il cartello in cima al Wall ("9 of 12 things came back to you") viene da due query di
**aggregazione**.

- `COUNT(*)` conta **tutte** le righe: i prestiti che ho fatto.
- `COUNT(returned_at)` conta solo le righe in cui `returned_at` **non è NULL**: quelli restituiti.
  Con una query sola abbiamo due numeri, senza scrivere un `WHERE` diverso.
- L'"amico più affidabile": prendiamo i miei prestiti restituiti, li **raggruppiamo** per chi li ha
  ricevuti (`GROUP BY loans.borrower_id`) e contiamo quanti per gruppo. Poi li ordiniamo dal più alto
  (`ORDER BY returned DESC`, a parità di numero in ordine alfabetico) e teniamo solo il primo
  (`LIMIT 1`).
- `fetchone()` restituisce una riga o `None`: se non ho mai riavuto niente, `most_reliable` resta
  `None` e il template non mostra la frase.

:::orale
The stats use aggregate functions. COUNT star counts all my loans, while COUNT of returned_at counts
only the rows where it is not NULL, so one query gives both numbers. The most reliable friend groups
my returned loans by borrower, orders the groups by count and keeps the first one with LIMIT 1.
:::

## Chi sono i miei amici
code: app.py | def get_friends | ).fetchall()
mark: FROM friendships JOIN users ON users.id = friendships.friend_id
app: /friends
highlight: #friends-list
login: fede

Grazie alle amicizie salvate in doppio, "i miei amici" è un JOIN semplice: dalle righe di
`friendships` con `user_id` uguale al mio id, prendiamo i `friend_id` e li uniamo a `users` per
avere i nomi, in ordine alfabetico.

`get_friends` è usata in quattro posti: la pagina Amici, il modulo "New loan" (il menu con gli amici),
il controllo su chi può vedere un prestito e la pagina di errore 413.

:::orale
get_friends joins friendships with users: it takes the friend ids of my rows and returns their ids
and usernames, sorted by name. Since every friendship is stored in both directions, this one simple
query is enough.
:::

## Aggiungere e togliere amici: INSERT OR IGNORE e DELETE
code: app.py | # Two rows: me -> them and them -> me. | return jsonify(ok=True, is_friend=False)
mark: INSERT OR IGNORE INTO friendships ;; DELETE FROM friendships ;; db.commit()
app: /friends
highlight: #others-list
login: fede

- **Aggiungere** scrive le due righe, A→B e B→A. `INSERT OR IGNORE` vuol dire: se la riga esiste già
  (violerebbe la chiave primaria), saltala senza errore. Così premere "Add" due volte non fa danni.
- **Togliere** cancella le due direzioni con un solo `DELETE`: la condizione con `OR` prende tutte e
  due le righe.
- `db.commit()` rende definitive le modifiche: finché non c'è il commit, sono una **transazione** in
  corso, e o passano tutte o nessuna.
- I prestiti tra due persone **restano** anche se smettono di essere amiche: cancelliamo solo
  l'amicizia.

:::orale
Adding a friend inserts two rows with INSERT OR IGNORE, so pressing it twice is harmless. Removing
deletes both directions with one DELETE. Both end with commit, so the two rows always change
together. Loans between the two people are kept.
:::

## I dati di esempio
code: seed.py | # lender, borrower (user or plain name) | ("fede", "sara", {"title": "Web Technologies notes"} > ]
mark: ("fede", "marco", {"title": "Black umbrella"}, "umbrella", 60, -47, False), ;; ("fede", "Grandma"
app: /wall
login: fede

`flask --app app seed` ricrea il database e lo riempie: cinque utenti (password `password123`),
le loro amicizie e una dozzina di prestiti. Così l'app sembra viva dal primo avvio, e la demo
all'esame mostra subito il Wall pieno.

Ogni riga di `LOANS` dice: chi presta, a chi (un utente o solo un nome), cosa, quale foto, **quanti
giorni fa** è stato prestato e **tra quanti giorni scade** (negativo = già in ritardo). Le date sono
**relative a oggi**: `seed_database()` le calcola con `today + timedelta(days=...)`. Per questo
l'ombrello è sempre "47 days late", qualunque giorno lanci il comando.

Il pulsante **Ripristina dati** in alto in questa guida chiama proprio `seed_database()`.

:::orale
The seed command recreates the database with five demo users and about a dozen loans. All dates
are relative to today, so the overdue loans are always overdue, whatever day we run it.
:::
