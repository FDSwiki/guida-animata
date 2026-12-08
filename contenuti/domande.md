Domande probabili all'orale. Ogni domanda: risposta da dire (in inglese), spiegazione in italiano
e il punto esatto del codice. Formato: "## domanda", poi area e code, poi il testo.

## Walk us through what happens when a user opens the Loans page.
area: tutti
code: app.py | @app.route("/loans") | history=[loan for loan in loans > )

:::risposta
The browser sends GET /loans with the session cookie. load_logged_in_user loads the user into g,
login_required lets the request through, and loans_list runs one SQL query for all my loans. Python
prepares each row with describe_loan, splits them into lent, borrowed and history, and
render_template fills the Jinja template, which is sent back as HTML.
:::

È il giro completo: browser → Flask (rotta) → Python → SQLite → Jinja → browser. Cita i nomi delle
funzioni: `load_logged_in_user`, `login_required`, `loans_list`, `describe_loan`, `render_template`.

## Where is the database schema and what tables do you have?
area: dati
code: schema.sql | CREATE TABLE users | );

:::risposta
In schema.sql. Three tables: users, friendships, which is a join table for the many-to-many
friendship between users, and loans, which links a lender and a borrower to the users table with
foreign keys.
:::

Tre tabelle, due relazioni: `friendships` collega `users` a sé stessa (molti-a-molti),
`loans` punta a `users` due volte (chi presta, chi riceve).

## Why do you store each friendship twice?
area: dati
code: schema.sql | -- A friendship is stored twice | );

:::risposta
So that "who are my friends" is always one simple query on user_id. The cost is writing two rows when
we add or remove a friend, but we always do it in the same transaction, so the two rows never get out
of sync.
:::

È una denormalizzazione voluta: letture semplici, scritture doppie ma sempre insieme (`INSERT OR
IGNORE` ×2 e un solo `DELETE`, un solo `commit`).

## How can a loan go to someone who has no account?
area: dati
code: schema.sql | CHECK ((borrower_id IS NULL) <> (borrower_name IS NULL)) | CHECK ((borrower_id IS NULL) <> (borrower_name IS NULL))

:::risposta
The loan has two columns: borrower_id for a registered user and borrower_name for a typed name. A
CHECK constraint works as an exclusive or: exactly one of them must be filled. In queries we use a
LEFT JOIN on the borrower so those loans are not lost.
:::

Il CHECK confronta due condizioni booleane con `<>`: devono essere diverse, quindi una vera e una
falsa. Collega anche il LEFT JOIN di `LOAN_QUERY`.

## Why is money stored in cents?
area: dati
code: loans.py | def parse_amount | return cents if 0 < cents <= MAX_AMOUNT_CENTS else None

:::risposta
Floating point numbers are not exact, for example 0.1 plus 0.2 is not exactly 0.3. Integers in cents
are always exact. parse_amount converts the typed text into cents and format_money converts it back.
:::

12,50 € = `1250`. È quello che fanno banche e sistemi di pagamento.

## What is the difference between JOIN and LEFT JOIN in your loan query?
area: dati
code: app.py | LOAN_QUERY = ( | )

:::risposta
We join the users table twice with aliases, lender and borrower. The lender always exists, so an
inner JOIN is fine. The borrower may be NULL when the loan goes to someone without an account: an
inner join would drop those rows, the LEFT JOIN keeps them with a NULL username.
:::

Alias = la stessa tabella con due nomi. LEFT JOIN = "tieni la riga anche se a destra non c'è niente".

## Explain the Wall of Shame query.
area: dati
code: loans.py | def wall_loans | ).fetchall()

:::risposta
It selects loans that are still open, returned_at IS NULL, and past their due date. Then a privacy
rule: I am the lender or the borrower, or both the lender and the borrower are my friends, which we
check with two subqueries on the friendships table. A friend's loan to a stranger stays private.
:::

Tre condizioni in `AND`. La sottoquery `IN (SELECT friend_id FROM friendships WHERE user_id = ?)` è la
lista dei miei amici.

## How do you compute the "9 of 12 things came back" numbers?
area: dati
code: loans.py | def my_stats | "most_reliable": best["username"] if best else None, > }

:::risposta
With aggregate functions. COUNT star counts all the loans I made, COUNT of returned_at counts only
rows where it is not NULL, so one query gives both numbers. The most reliable friend uses GROUP BY on
the borrower, ORDER BY the count descending and LIMIT 1.
:::

`COUNT(colonna)` ignora i NULL: è il trucco che permette due numeri in una query.

## What does PRAGMA foreign_keys = ON do and why do you need it?
area: dati
code: db.py | def get_db | return g.db

:::risposta
SQLite ignores foreign key constraints unless you switch them on for each connection. Without it,
REFERENCES and ON DELETE CASCADE would do nothing. We run it every time get_db opens a connection.
:::

È per compatibilità con le vecchie versioni di SQLite: va attivato a ogni connessione.

## How do you prevent SQL injection?
area: tutti
code: app.py | def login( > username = request.form.get("username", "").strip() | ).fetchone()

:::risposta
Every query uses question mark placeholders and passes the values separately as a tuple. The user's
input is never concatenated into the SQL text, so it cannot change the query.
:::

Mai f-string o `+` dentro l'SQL con dati dell'utente. Vale per tutte le query del progetto.

## How does login work and where do you keep the logged-in user?
area: server
code: app.py | @app.route("/login", methods=["GET", "POST"]) | return render_template("auth/login.html"

:::risposta
The login route finds the user by username and checks the password with check_password_hash. On
success it clears the session and stores only the user id. Flask stores the session in a cookie
signed with the secret key. Before every request, load_logged_in_user reads that id and loads the
user into g.user.
:::

Sessione = cookie **firmato**, non criptato: dentro solo l'id. `g` vive per una sola richiesta.

## How are passwords stored?
area: server
code: app.py | # We never store the password itself, only a salted hash. | db.commit()

:::risposta
Never in clear text. We store a salted hash made with Werkzeug's generate_password_hash, which uses
scrypt. At login check_password_hash recomputes the hash and compares it.
:::

Hash = a senso unico. Sale = valore casuale diverso per ogni utente.

## What is a decorator? Show us one you wrote.
area: server
code: app.py | def login_required(view): | return wrapped_view

:::risposta
A decorator is a function that takes a function and returns a new one. login_required wraps a view:
the wrapper checks that someone is logged in, redirects to the login page or returns a 401 JSON error
otherwise, and then calls the original view. functools.wraps keeps the original name, which Flask
uses as the endpoint.
:::

Funzione di ordine superiore + closure. Si usa con `@login_required` sopra le rotte. Anche
`@app.route` è un decoratore.

## Why does the register route accept both GET and POST?
area: server
code: app.py | @app.route("/register", methods=["GET", "POST"]) | return render_template("auth/register.html"

:::risposta
GET shows the empty form, POST receives the submitted fields. After a successful POST we redirect,
which is the Post/Redirect/Get pattern: reloading the page does not submit the form again. On errors
we render the form again with the messages and the typed username.
:::

`request.method` dice quale dei due. `request.form` contiene i campi del POST.

## What is url_for and why don't you write URLs by hand?
area: server
code: app.py | @app.route("/") | return redirect(url_for("login"))

:::risposta
url_for builds a URL from the name of the route function. If we change a URL in the route decorator,
every link and redirect updates automatically. We use it in Python and in the templates, also for
static files.
:::

`url_for('static', filename='css/style.css')` nei template.

## Why does a stranger get 404 and not 403 when opening someone else's loan?
area: server
code: app.py | def get_visible_loan | return describe_loan(row, date.today(), me)

:::risposta
With 403 the stranger would learn that the loan exists. With 404 they learn nothing. We use 403 only
for people who can see the loan but cannot do the action, like the borrower trying to mark it as
returned.
:::

Regola di visibilità: chi presta, chi riceve, o amico di entrambi.

## What does the return_loan route return, and why JSON?
area: server
code: app.py | @app.route("/loans/<int:loan_id>/return", methods=["POST"]) | return jsonify(ok=True, returned_at=returned_at)

:::risposta
It is called by JavaScript with fetch, so it returns a small JSON object instead of a page, with ok
true and the return date. The page updates without reloading. It is idempotent: if the loan is already
returned, it keeps the first date.
:::

JSON = dati, non presentazione. `jsonify` imposta il Content-Type giusto.

## How do you handle file uploads safely?
area: server
code: images.py | def save_photo | return filename, False

:::risposta
The form uses multipart encoding and the file arrives in request.files. We limit the size to 8
megabytes, check the extension against an allowlist, open it with Pillow to prove it is a real image,
shrink it and save it under a random uuid name, never the user's file name.
:::

Collega `MAX_CONTENT_LENGTH` (413) e l'error handler che rimostra il modulo.

## What happens if rembg is not installed on the professor's computer?
area: server
code: images.py | # Try to load rembg. | REMBG_AVAILABLE = False

:::risposta
Nothing breaks. We import rembg inside a try block; if it fails, REMBG_AVAILABLE is false and photos
are saved normally and shown in a white frame instead of as a sticker. It is graceful degradation.
:::

Catturiamo anche `SystemExit`, perché rembg senza il pacchetto cpu chiama `sys.exit()`.

## Where do you validate the new loan form, and why in two places?
area: server
code: loans.py | def validate_loan_form | errors["category"] = "Choose object or money."

:::risposta
In the browser with loan-form.js, for immediate feedback, and on the server with validate_loan_form in
loans.py, which is the real check, because anything coming from the browser can be modified. The
server also checks that the borrower is really one of my friends.
:::

Le regole sono le stesse nei due posti (il commento in `loan-form.js` lo dice).

## Why is the loan status not stored in the database?
area: server
code: loans.py | def loan_status | +13

:::risposta
Because it depends on today's date. A stored status would be wrong tomorrow. We compute it every time
from the due date with loan_status, a pure function that takes today as a parameter, so it is easy to
test.
:::

Dato derivato → si calcola. Una sola fonte di verità: `due_date` e `returned_at`.

## How did you test the application?
area: server
code: tests/conftest.py | def app(): | os.unlink(db_path)

:::risposta
With 69 automated pytest tests. Fixtures in conftest.py give every test a fresh app with a temporary
database and a test client that sends requests without a real server. We test the pure functions,
every route, the permissions, the wall query and the edge cases found in review.
:::

Lanciare `pytest` nella cartella del progetto. I file seguono le aree dell'app.

## What is template inheritance in Jinja?
area: interfaccia
code: templates/base.html | {% block header %}{% endblock %} | </main>

:::risposta
base.html contains the parts shared by every page: the head, the stylesheet, the app frame and the tab
bar. It defines blocks. Each page starts with extends base.html and fills only its blocks, like title
and content. A change in base.html changes every page.
:::

Altri strumenti: `{% include %}` per i pezzi (`_loan_row.html`), `{% macro %}` per pezzi con parametri
(`friends.html`).

## Which semantic HTML elements did you use, and why?
area: interfaccia
code: templates/loans/detail.html | {% block content %} | {% endblock %}

:::risposta
main for the content, nav for the tab bar, header, section, article for a loan, a definition list dl
for label and value pairs, fieldset and legend to group form choices, details and summary for the
history. They describe meaning, which helps screen readers and makes the code readable.
:::

Slide HTML 2, p. 7-8. Contrario: `div` e `span` senza significato.

## How did you make the forms accessible?
area: interfaccia
code: templates/auth/register.html | <div class="field {{ 'has-error' if errors.username }}"> | </div>

:::risposta
Every input has a visible label linked with for and id. Errors appear under the field, and the input
points to them with aria-describedby so screen readers read them. Form-level errors have role alert.
We use autocomplete hints and the right input types for mobile keyboards.
:::

Anche `focus-visible` nel CSS e `firstWrong.focus()` nel JS.

## How does the server pass the rotation of each note to the CSS?
area: interfaccia
code: templates/wall.html | style="--tilt: {{ loan.tilt }}deg" | style="--tilt: {{ loan.tilt }}deg"

:::risposta
Python computes a tilt from the loan id, Jinja writes it into an inline CSS custom property, --tilt,
and the stylesheet uses it in transform rotate with var. Because it comes from the id, each note always
has the same angle.
:::

Server → HTML → CSS. Il calcolo è in `wall_loans`: `(id * 7) % 9 - 4`.

## What are CSS custom properties and how did you use them?
area: interfaccia
code: static/css/style.css | 2. Design tokens | --tabbar-height: 64px;

:::risposta
Variables defined on :root with two dashes and used with var(). We use them as design tokens: colours,
textures, fonts, a 4 pixel spacing scale, radii, shadows and timings. One change updates the whole app.
:::

Non sono nelle slide: spiegale con l'esempio di `--accent`.

## How did you build the layout? Flexbox or grid?
area: interfaccia
code: static/css/style.css | 4. App frame | 5. Page header

:::risposta
Both, each where it fits. Flexbox is for one dimension: the app frame is a flex column where the
scroller takes the remaining space and the tab bar stays fixed at the bottom. Grid is for two
dimensions: the Wall of Shame grid and the facts of a loan.
:::

`flex: 1; min-height: 0; overflow-y: auto` sul contenuto che scorre.

## How is the app responsive?
area: interfaccia
code: static/css/style.css | /* On a computer, the wall gets wider | padding-inline: var(--space-6);

:::risposta
It is mobile first: the base rules are for phones, and min-width media queries add rules for larger
screens. From 560 pixels the app floats like a notebook on the desk, from 800 pixels the wall gets
wider with three columns. The viewport meta tag makes phones use the real screen width.
:::

`dvh` per l'altezza visibile sul telefono, con `vh` come riserva.

## Explain the selector input:checked + .segment.
area: interfaccia
code: static/css/style.css | /* The chosen segment is a little card of paper | box-shadow: 0 2px 0 var(--ink);

:::risposta
The plus is the adjacent sibling combinator: it selects the .segment label that comes right after a
checked radio input. So the chosen option is highlighted with CSS only, no JavaScript. The radio is
transparent but still focusable, so the keyboard works.
:::

Pseudo-classe `:checked` + combinatore `+`.

## What is a pseudo-element? Where did you use one?
area: interfaccia
code: static/css/style.css | .tab.is-active::before { | animation: tab-stick var(--normal) var(--ease-out);

:::risposta
An element created by CSS, not present in the HTML, with ::before or ::after and a content property.
We use ::before for the paper label behind the active tab, and for the loading spinner in buttons.
:::

Pseudo-classe (`:hover`, uno stato) ≠ pseudo-elemento (`::before`, un pezzo in più).

## How do you respect users who don't want animations?
area: interfaccia
code: static/css/style.css | @media (prefers-reduced-motion: reduce) { | transition-duration: 1ms !important;

:::risposta
With the prefers-reduced-motion media query: if the user asked the operating system to reduce motion,
all animations and transitions last one millisecond. Our animations are short and only animate
transform and opacity.
:::

È accessibilità: alcune persone soffrono di nausea con il movimento.

## What is the DOM and how do you change it?
area: server
code: static/js/friends.js | function updateButton(button, isFriend) { | button.classList.toggle("button-primary", !isFriend);

:::risposta
The DOM is the tree of objects the browser builds from the HTML. JavaScript finds elements with
getElementById, querySelector or closest, and changes them: textContent for text, classList for
classes, dataset for data attributes, the hidden property, and insertBefore to move elements.
:::

Slide 08, p. 15-18 e 23-24.

## What is event delegation? Where do you use it?
area: server
code: static/js/friends.js | document.addEventListener("click", async function (event) { | if (!button) { > }

:::risposta
Instead of one listener per button, one listener on a common ancestor, the document, catches the
clicks that bubble up. event.target.closest finds the button that was clicked. It also works for rows
that we move between the two lists after the page loaded.
:::

Lo stesso in `loan-form.js` con un solo `change` sul form.

## How does fetch work in your code? What do async and await do?
area: server
code: static/js/return-loan.js | returnButton.addEventListener("click", async function () { | returnButton.hidden = true;

:::risposta
fetch sends an HTTP request in the background and returns a promise. Inside an async function, await
waits for the result without blocking the page. We send a POST, check response.ok, parse the JSON
with response.json, and update the DOM. Errors go to the catch block.
:::

Asincrono: la pagina resta usabile mentre aspetta il server.

## Why do you check both response.ok and result.ok?
area: server
code: static/js/return-loan.js | // Trust the answer only if the server really says ok: true. | throw new Error("Server answered " + response.status);

:::risposta
response.ok only says the HTTP status was in the 200 range. result.ok is what our server says in the
JSON. We show success only when both are true. And with the Accept header, an expired session returns
a 401 JSON error instead of a login page that could look like a success.
:::

Viene da un difetto trovato in revisione: senza, una sessione scaduta sembrava un successo.

## What does event.preventDefault do in your form?
area: server
code: static/js/loan-form.js | form.addEventListener("submit", function (event) { | button.textContent = photoInput.files.length

:::risposta
It cancels the browser's default action, here sending the form. We call it when checkForm finds an
error, so the user sees the messages immediately. If everything is valid, the form is submitted
normally.
:::

Durante l'invio il bottone si disattiva e mostra "Saving…".

## Why textContent and not innerHTML?
area: tutti
code: static/js/friends.js | button.textContent = isFriend ? "Friends" : "Add"; | button.textContent = isFriend ? "Friends" : "Add";

:::risposta
textContent always inserts plain text. innerHTML parses HTML, so a username containing a script tag
could run code: that is cross-site scripting. On the server side Jinja escapes everything by default,
so we are protected in both places.
:::

XSS: lato server Jinja (autoescape), lato client `textContent`.

## How do you protect against CSRF?
area: tutti
code: app.py | # "Lax": the browser does not send our cookie | SESSION_COOKIE_SAMESITE="Lax",

:::risposta
The session cookie is SameSite Lax, so the browser does not send it with a POST coming from another
website. And every action that changes data is a POST, including logout, while GET requests never
change anything.
:::

Un token CSRF sarebbe un miglioramento futuro possibile.

## What would you improve with more time?
area: tutti
code: README.md | ## 6. Limits and future improvements | HTTPS.

:::risposta
Notifications when a loan is about to expire, editing and deleting loans, password recovery, letting
the borrower record loans too, moving background removal to a background job, and deploying with a
production server like Gunicorn and HTTPS.
:::

È la sezione 6 del README: conta nel voto "deployment e manutenzione".

## How did you split the work?
area: tutti
code: README.md | ## 5. Team and roles | | Everyone |

:::risposta
We wrote the code together, in person, discussing every part. Each of us was responsible for one
area: the database and the queries, the interface and the style sheet, and the server with the
JavaScript and the tests. Idea, testing, documentation and presentation were shared.
:::

Collaborazione = 6 punti. Ognuna dice la sua area e sa rispondere anche sulle altre in generale.
