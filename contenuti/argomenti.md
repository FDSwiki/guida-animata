Argomenti del corso e dove sono nel codice. "slide:" indica il mazzo e la pagina del PDF
(00 intro, 01-02 HTML, 03 lab HTML, 04-05 CSS, 06 lab CSS, 07-08 JS, PG guida al progetto).

## Client e server, HTTP
code: app.py | Prestami - keep track | Run it with:
slide: 08 p. 8-10 (lato client e lato server), 00 p. 8 (HTTP tra gli argomenti)

Il browser chiede, Flask risponde. Ogni tocco è una richiesta HTTP con un metodo (GET o POST).

## HTML semantico
code: templates/base.html | <div class="app"> | </nav>
slide: 02 p. 7-8 (elementi semantici), 02 p. 9-11 (div e span)

`main`, `nav`, `header`, `section`, `article`, `dl`, `fieldset`, `details`.

## Form, label, tipi di input, GET e POST
code: templates/auth/login.html | <form method="post" | </form>
slide: 08 p. 25-30 (form, label/for, tipi di input, action/method), 03 p. 2 (lab)

Ogni campo ha la sua label; il server legge i campi con `request.form`.

## Attributi data- e hidden
code: templates/friends.html | data-user-id="{{ person.id }}" | data-is-friend=
slide: 02 p. 38-39 (hidden, data-*)

Il server scrive i dati nell'HTML, il JavaScript li legge con `dataset`.

## Template Jinja: extends, block, include, macro
code: templates/base.html | {% block header %}{% endblock %} | </main>
slide: non nelle slide (strumento di Flask)

`base.html` più blocchi, `_loan_row.html` incluso, macro `person_row`.

## Selettori CSS e pseudo-classi
code: static/css/style.css | /* The chosen segment is a little card of paper | box-shadow: 0 2px 0 var(--ink);
slide: 04 p. 16-27 (elemento, classe, id, discendente, figlio, attributo, pseudo-classi)

Usiamo anche il fratello adiacente `+`, `:checked`, `:focus-visible`, `:nth-child`.

## Specificità, cascata, !important
code: static/css/style.css | /* The "hidden" attribute always wins | display: none !important;
slide: 05 p. 18-33

`[hidden]` con `!important` vince su qualunque `display` delle nostre regole.

## Box model e box-sizing
code: static/css/style.css | 3. Base and accessibility helpers | box-sizing: border-box;
slide: 05 p. 4 e 34-36 (box model); box-sizing non nelle slide

`border-box`: la larghezza comprende padding e bordo.

## position relative e absolute
code: static/css/style.css | /* A strip of masking tape | transform: translateX(-50%) rotate(-4deg);
slide: 05 p. 37-42

Il nastro è `absolute` dentro il biglietto `relative`; idem il timbro "Returned".

## Unità di misura
code: static/css/style.css | 4. App frame | height: 100dvh;
slide: 04 p. 28-30 (px, %, em, rem); vh e dvh non nelle slide

px per bordi e spazi, `fr` nella grid, `dvh` per l'altezza del telefono.

## Flexbox
code: static/css/style.css | 4. App frame | 5. Page header
slide: non nelle slide (solo un'istruzione nel lab 09 p. 2)

La colonna dell'app: `display: flex; flex-direction: column`, il contenuto con `flex: 1`.

## Grid
code: static/css/style.css | 15. Wall of Shame: a real wall > .wall-grid { | gap: var(--space-8) var(--space-4);
slide: non nelle slide

Il Wall: `grid-template-columns: repeat(2, minmax(0, 1fr))`.

## Responsive e media query
code: static/css/style.css | /* On a computer, the wall gets wider | padding-inline: var(--space-6);
slide: non nelle slide (solo menzione 04 p. 2 e media="screen|print" 04 p. 6-7)

Mobile first con `min-width`; meta viewport in `base.html`.

## Variabili CSS
code: static/css/style.css | 2. Design tokens | --tabbar-height: 64px;
slide: non nelle slide

Design token in `:root`, usati con `var()`.

## Transizioni, animazioni, transform
code: static/css/style.css | 18. Animations (all of them | transition-duration: 1ms !important;
slide: non nelle slide

`@keyframes`, `transform`, `prefers-reduced-motion`.

## DOM: trovare e modificare elementi
code: static/js/friends.js | function moveRow(row, isFriend) { | targetList.insertBefore(row, next || null);
slide: 08 p. 15-18 (DOM), 08 p. 23-24 (getElementById, querySelectorAll, creare e aggiungere)

Anche `closest`, `classList`, `textContent`, `insertBefore`.

## Eventi
code: static/js/segments.js | segment.addEventListener("click", function () { | +5
slide: 08 p. 21 e 28-30 (onclick, onchange, window.onload); addEventListener non nelle slide

Noi usiamo `addEventListener`, la delegazione e `preventDefault`.

## Variabili e funzioni in JavaScript
code: static/js/loan-form.js | function checkForm() { | return true;
slide: 07 p. 8-9 e 18 (let, var, const), 08 p. 6-7 (funzioni e arrow function), 08 p. 6 (forEach)

`const` e `let`, funzioni con nome, callback passate a `forEach`.

## fetch, async/await, JSON
code: static/js/return-loan.js | const response = await fetch( | const result = await response.json();
slide: non nelle slide (08 p. 9 nomina solo le richieste asincrone)

Aggiungere amici e chiudere prestiti senza ricaricare la pagina.

## Flask: rotte, GET/POST, template, errori
code: app.py | @app.route("/register", methods=["GET", "POST"]) | return render_template("auth/register.html"
slide: non nelle slide (richiesto da PG p. 2)

Rotte con decoratori, `request`, `render_template`, `redirect`, `jsonify`, `errorhandler`.

## Sessioni e cookie
code: app.py | @app.before_request | ).fetchone()
slide: non nelle slide (00 p. 8 tra gli argomenti)

`session` firmata con la `SECRET_KEY`, `g.user` caricato prima di ogni richiesta.

## SQLite e SQL
code: schema.sql | CREATE TABLE loans | );
slide: non nelle slide (00 p. 8 e PG p. 2)

Tabelle, chiavi, vincoli, JOIN, GROUP BY, query parametrizzate.

## Sicurezza
code: app.py | def get_visible_loan | return describe_loan(row, date.today(), me)
slide: non nelle slide (00 p. 7-8 "cyber security")

Hash delle password, SQL injection, XSS, CSRF, permessi, upload.

## Test
code: tests/conftest.py | def app(): | os.unlink(db_path)
slide: non nelle slide (criterio di voto "testato", PG p. 2)

69 test con pytest e il test client di Flask.
