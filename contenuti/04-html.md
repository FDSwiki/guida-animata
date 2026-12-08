# Le pagine: HTML semantico e template Jinja
area: interfaccia
summary: Ereditarietà dei template, blocchi, include e macro, form accessibili, ARIA, attributi data-.

Le pagine sono in `templates/`. Non sono HTML fisso: sono **template Jinja**, cioè HTML con dei
"buchi" che il server riempie a ogni richiesta. Jinja ha tre tipi di segni:

- `{{ ... }}` **stampa** un valore: `{{ loan.title }}`.
- `{% ... %}` è **logica**: `{% if %}`, `{% for %}`, `{% block %}`, `{% extends %}`, `{% include %}`.
- `{# ... #}` è un **commento**: non arriva al browser.

:::corso
HTML semantico: slide HTML 2 (02), p. 7-8 (`header`, `nav`, `article`, `section`, `footer`, `time`…).
Struttura di base di una pagina: slide HTML 1 (01), p. 19-30. Form, `label`/`for`, tipi di input:
slide 08, p. 25-30 e laboratorio HTML (03). Attributi `data-*` e `hidden`: slide 02, p. 38-39.
:::

:::oltre
I template Jinja (ereditarietà, blocchi, include, macro) non sono nelle slide: sono lo strumento con
cui Flask genera l'HTML.
:::

## Il layout di base: base.html
code: templates/base.html | <!DOCTYPE html> | </html>
mark: <meta name="viewport" ;; {% block content %}{% endblock %} ;; url_for('static', filename='css/style.css') ;; {% if g.user %} ;; aria-current="page"
app: /loans
highlight: .tabbar
login: fede

Tutte le pagine **estendono** questo file. Contiene quello che è uguale ovunque: `<head>`, il foglio di
stile, la cornice dell'app, la barra in basso. Le pagine riempiono solo i **blocchi**.

- `{% block title %}`, `{% block header %}`, `{% block content %}`, `{% block scripts %}`: sono i
  "buchi". `body_class` permette a una pagina di aggiungere una classe al `<body>` (il Wall usa
  `page-wall` per lo sfondo a muro).
- `<meta name="viewport" ...>`: senza, il telefono mostrerebbe la pagina come un PC rimpicciolito.
  È la base del **responsive**.
- `url_for('static', filename='css/style.css')` costruisce il percorso del CSS.
- La **skip link** "Skip to content" è invisibile finché non premi Tab: chi usa la tastiera salta
  subito al contenuto.
- `<main>` e `<nav aria-label="Main">` sono elementi **semantici**: dicono cosa sono, e gli screen
  reader li usano per orientarsi.
- La barra in basso compare solo `{% if g.user %}`. `aria-current="page"` dice agli screen reader
  qual è la pagina attuale; la classe `is-active` la evidenzia per gli occhi.

:::paradigma
**Ereditarietà dei template** (DRY): la struttura comune è scritta una volta. Cambiare la barra in
basso qui la cambia in tutte le pagine.
:::

:::orale
base.html is the layout every page extends. It holds the head, the stylesheet, the app frame and the
tab bar, and defines blocks like title, header, content and scripts that each page fills. It uses
semantic elements like main and nav, a skip link for keyboard users and aria-current on the active
tab.
:::

## Una pagina che estende la base: il login
code: templates/auth/login.html | {% extends "base.html" %} | </section> > {% endblock %}
mark: {% extends "base.html" %} ;; <form method="post" action="{{ url_for('login') }}" class="form" novalidate> ;; <label for="username">Username</label> ;; role="alert" ;; autocomplete="current-password"
app: /login
highlight: form
login: none

Ecco una pagina completa: è corta perché eredita tutto il resto da `base.html` con `{% extends %}`.
Il contenuto suo va nel blocco `content`.

- `<form method="post" action="...">`: i campi vengono mandati con **POST** alla rotta `login`.
- `<label for="username">` collegata a `<input id="username">`: cliccando l'etichetta si attiva il
  campo, e lo screen reader legge "Username" quando ci arrivi. Ogni campo ha la sua etichetta
  **visibile**.
- `name="username"` è il nome con cui il server legge il campo (`request.form["username"]`).
- `autocomplete="username"` e `"current-password"`: il gestore di password del browser sa cosa
  compilare. `autocapitalize="none"`: il telefono non mette la maiuscola al nome.
- `value="{{ username }}"`: se il login fallisce, il nome resta scritto.
- `role="alert"` sull'errore: gli screen reader lo leggono subito appena compare.
- `novalidate`: spegniamo i fumetti di errore del browser, perché mostriamo i nostri messaggi, sotto
  ogni campo, uguali su tutti i browser.

:::orale
login.html extends base.html and only fills the content block. The form posts to the login route.
Every input has a visible label linked with for and id, autocomplete hints for password managers, and
the error has role alert so screen readers announce it.
:::

## Errori campo per campo: la registrazione
code: templates/auth/register.html | <div class="field {{ 'has-error' if errors.username }}"> | </div>
mark: minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+" required ;; aria-describedby="username-hint" ;; {% if errors.username %}
app: /register
highlight: .field
login: none

Il campo username mostra come colleghiamo errori e aiuti al campo giusto.

- `class="field {{ 'has-error' if errors.username }}"`: Jinja aggiunge la classe `has-error` solo se
  c'è un errore, e il CSS colora il campo di rosso.
- `minlength`, `maxlength`, `pattern`, `required`: le **stesse regole** del server, scritte in HTML.
- Sotto il campo c'è **o** l'errore **o** il suggerimento ("Your friends will find you by this
  name."), con lo stesso `id="username-hint"`. `aria-describedby="username-hint"` dice allo screen
  reader di leggere quel testo insieme al campo: così sente anche il messaggio di errore.

:::orale
Each field shows either a hint or the server's error message under it, with the same id, and the
input points to it with aria-describedby, so screen readers read the error with the field. The HTML
attributes repeat the server's rules, but the server checks again.
:::

## La lista: schede accessibili e template ripetuti
code: templates/loans/list.html | <div class="segments" role="tablist" aria-label="Loans"> | </details>
mark: role="tablist" ;; aria-controls="panel-lent" ;; {% for loan in lent %}{% include "_loan_row.html" %}{% endfor %} ;; <details class="history paper">
app: /loans
highlight: .segments
login: fede

- Il selettore "I lent / I borrowed" è un **gruppo di schede**: i ruoli ARIA `tablist`, `tab` e
  `tabpanel`, con `aria-selected` e `aria-controls`, dicono agli screen reader che sono schede e quale
  pannello comandano. La parte che cambia scheda è JavaScript (`segments.js`).
- `{% for loan in lent %}{% include "_loan_row.html" %}{% endfor %}`: per ogni prestito Jinja
  inserisce il pezzo di template `_loan_row.html`. Lo stesso pezzo serve per tre liste.
- `{% if lent %} ... {% else %}`: se la lista è vuota, uno **stato vuoto** gentile con un'azione
  ("Record a loan").
- `{{ lent|length }}`: `|length` è un **filtro** Jinja, conta gli elementi.
- La cronologia usa `<details>` e `<summary>`: un pannello che si apre e si chiude **senza una riga
  di JavaScript**, accessibile da tastiera.

:::orale
The loans page uses ARIA tab roles for the lent and borrowed switch. Each list loops over the loans
and includes the same partial template for every row. Empty lists show an empty state, and the
history uses details and summary, which open and close without JavaScript.
:::

## Pezzi riusabili: la riga di un prestito
code: templates/_loan_row.html | {# One loan in a list. Expects: loan #} | </li>
mark: url_for('loan_detail', loan_id=loan.id) ;; {% include "_sticker.html" %} ;; status-{{ loan.status }} ;; {{ loan.status_label }}
app: /loans
highlight: .loan-row
login: fede

Un **partial** (il trattino basso nel nome è la nostra convenzione: "non è una pagina intera").
Riceve la variabile `loan` dal ciclo che lo include.

- Tutta la riga è un link (`<a class="loan-row">`) alla pagina del prestito: un bersaglio grande,
  facile da toccare col pollice.
- `{% with size='small' %}{% include "_sticker.html" %}{% endwith %}`: include l'immagine del
  prestito passandogli una variabile in più, `size`.
- Il titolo: l'importo per i soldi, il nome per gli oggetti, e `×3` solo se la quantità è più di 1.
- Lo stato: classe `status-overdue` / `status-due_soon` / `status-ok` per il colore, **più** la frase
  in parole e un pallino. Il significato non è affidato solo al colore.

:::orale
_loan_row.html is a partial included for every loan. The whole row is a link to the detail page. The
status uses a CSS class for the colour, but also a dot and words, so the meaning does not depend on
colour alone.
:::

## L'immagine di un prestito: quattro casi
code: templates/_sticker.html | {% if loan.photo %} | {% endif %}
mark: {{ 'is-cut-out' if loan.photo_cut_out else 'is-framed' }} ;; alt="{{ loan.title }}" loading="lazy" ;; role="img" aria-label="{{ loan.amount_text }}"
app: /loans
highlight: .loan-thumb
login: fede

Un solo template decide come disegnare l'immagine di un prestito, ovunque compaia (liste, dettaglio,
Wall):

1. foto **scontornata** → classe `is-cut-out`: il CSS la trasforma in un adesivo con il bordo bianco;
2. foto **normale** → classe `is-framed`: una stampa con la cornice bianca;
3. **soldi** → una banconota disegnata in CSS con l'importo;
4. **oggetto senza foto** → un'etichetta di cartone con un'icona.

Accessibilità: l'`<img>` ha `alt` con il nome dell'oggetto; banconota ed etichetta sono `span`, quindi
diamo loro `role="img"` e `aria-label`, così lo screen reader le legge come immagini. `loading="lazy"`
fa scaricare le foto solo quando stanno per entrare nello schermo.

:::orale
_sticker.html chooses how to draw a loan: a cut-out sticker, a framed photo, a CSS banknote for money
or a tag icon. Images have alt text, and the CSS drawings get role img and an aria-label. Photos load
lazily.
:::

## Il modulo "New loan": cosa
code: templates/loans/new.html | <form method="post" action="{{ url_for('new_loan') }}" | <!-- Who -->
mark: enctype="multipart/form-data" ;; <fieldset class="segments segments-form"> ;; accept="image/*" capture="environment" ;; data-category="money" ;; inputmode="decimal"
app: /loans/new
highlight: .segments-form
login: fede

Il modulo più ricco dell'app.

- `enctype="multipart/form-data"`: **necessario** per mandare un file. Senza, arriverebbe solo il nome
  del file.
- "Object / Money" sono **radio button** dentro un `<fieldset>` con `<legend>`: è il modo semantico di
  raggruppare scelte collegate. I radio sono invisibili ma ancora usabili (anche da tastiera); quello
  che vedi sono le loro `<label>`, disegnate come pulsanti dal CSS.
- `<input type="file" accept="image/*" capture="environment">`: sul telefono apre direttamente la
  **fotocamera posteriore**.
- `data-category="object"` e `data-category="money"`: attributi **personalizzati** che il JavaScript
  legge per mostrare solo i campi della categoria scelta.
- `type="number" min="1" max="999"` e `inputmode="decimal"`: sul telefono compare la tastiera numerica
  giusta.
- `value="{{ values.get('title', '') }}"`: dopo un errore, il campo resta compilato.

:::orale
The new loan form is multipart because it sends a file. The category is a group of radio buttons in a
fieldset with a legend, styled as a segmented control. The file input opens the back camera on
phones. data-category attributes tell the JavaScript which fields belong to which category.
:::

## Il modulo "New loan": chi e quando
code: templates/loans/new.html | <!-- Who --> | Save loan
mark: <legend>Who has it</legend> ;; {% if not friends %}disabled{% endif %} ;; {% for friend in friends %} ;; <input type="date" id="due_date" name="due_date" min="{{ today }}"
app: /loans/new
highlight: fieldset.field
login: fede

- "Who has it" è un altro `fieldset`: due radio ("A friend" / "Someone not on Prestami"), poi **o** il
  menu `<select>` con gli amici **o** il campo per un nome. Anche qui `data-borrower` dice al JS quale
  mostrare.
- Senza amici il radio "A friend" è `disabled` e compare un link alla pagina Amici.
- `{% for friend in friends %}<option value="{{ friend.id }}">`: il menu è generato dal server. Il
  valore mandato è l'**id**, non il nome.
- `<input type="date" min="{{ today }}">`: il calendario del browser non permette date passate. Il
  server lo ricontrolla comunque.
- `<textarea maxlength="200">` per la nota.

:::orale
The borrower is either a friend, chosen in a select generated from the friend list with the user id
as value, or a typed name. The date input has a min attribute set to today, and the server checks
the same rule.
:::

## La pagina di un prestito
code: templates/loans/detail.html | {% block content %} | {% endblock %}
mark: data-loan-id="{{ loan.id }}" ;; <dl class="facts"> ;; id="returned-stamp" {% if not loan.returned_at %}hidden{% endif %} ;; {% if loan.i_lent and not loan.returned_at %}
app: /loans/2
highlight: .facts
login: fede

- `<article>`: un contenuto che sta in piedi da solo, il prestito.
- `data-loan-id="{{ loan.id }}"`: il server scrive l'id nell'HTML, e `return-loan.js` lo legge per
  sapere quale prestito chiudere.
- La frase sulle persone ha tre casi: "You lent it to…", "…lent it to you", oppure, per un prestito
  tra due amici aperto dal Wall, "giulia lent it to marco".
- `<dl>`, `<dt>`, `<dd>`: una **lista di definizioni**, la scelta semantica per coppie
  etichetta/valore (Quantity: 1, Since: …, Due: …).
- Il timbro "Returned" è **sempre** nella pagina, ma con `hidden` finché il prestito è aperto: il
  JavaScript deve solo togliere `hidden`.
- Il bottone "Mark as returned" esiste solo per **chi ha prestato** e solo se il prestito è aperto.
  Il server comunque rifiuta (403) chiunque altro.

:::orale
The detail page is an article. The server writes the loan id into a data attribute for the
JavaScript. The facts use a definition list, the semantic choice for label and value pairs. The
returned stamp is already in the page with the hidden attribute, and the button is only rendered for
the lender of an open loan.
:::

## Una macro: la riga di una persona
code: templates/friends.html | {% macro person_row(person, is_friend) %} | {% block content %} > {% endblock %}
mark: {% macro person_row(person, is_friend) %} ;; data-name="{{ person.username|lower }}" ;; data-user-id="{{ person.id }}" ;; {{ person_row(person, true) }} ;; <label for="friend-search" class="visually-hidden">
app: /friends
highlight: .search
login: fede

- `{% macro person_row(person, is_friend) %}` definisce una **macro**: una funzione dei template, con
  parametri. Poi la chiamiamo due volte: `person_row(person, true)` per gli amici e
  `person_row(person, false)` per gli altri. Rispetto a un `include`, la macro riceve argomenti
  espliciti.
- Ogni riga porta i suoi dati per il JavaScript: `data-name` (il nome in minuscolo, per la ricerca),
  `data-user-id` e `data-is-friend` (per il bottone).
- Il bottone dice "Add" o "Friends", ma `aria-label` dice per esteso "Add marco" / "Remove marco":
  fuori contesto, "Add" non basterebbe a chi usa uno screen reader.
- La casella di ricerca ha una `<label>` **nascosta solo alla vista** (`visually-hidden`): l'icona
  della lente basta agli occhi, lo screen reader legge "Search people".
- Le frasi per le liste vuote ci sono sempre, con `hidden` quando servono: il JS le mostra se sposti
  l'ultimo amico.

:::orale
friends.html defines a Jinja macro, a template function with parameters, and calls it for friends and
for everybody else. Each row carries data attributes for the JavaScript: the lowercase name for
search, the user id and the friend state. The button has a full aria-label, and the search input has
a visually hidden label.
:::

## Il Wall: dal server al CSS
code: templates/wall.html | {% if items %} | {% endif %}
mark: style="--tilt: {{ loan.tilt }}deg" ;; url_for('loan_detail', loan_id=loan.id, back='wall') ;; <span class="visually-hidden">Lent by {{ loan.lender_name }}.</span> ;; aria-hidden="true"
app: /wall
highlight: .wall-note
login: fede

- `style="--tilt: {{ loan.tilt }}deg"`: qui il **server passa un valore al CSS**. Python calcola la
  rotazione, Jinja la scrive in una variabile CSS, e il foglio di stile la usa con
  `transform: rotate(var(--tilt))`.
- Tutto il biglietto è un link al prestito, con `back='wall'` nella query string.
- Il nastro adesivo è uno `<span aria-hidden="true">`: è decorazione, lo screen reader lo salta.
- "Lent by fede." è `visually-hidden`: non c'è spazio per scriverlo sul biglietto, ma chi usa lo
  screen reader lo sente.
- Se non ci sono ritardi, `{% else %}` mostra "The wall is clean."

:::orale
On the wall each note gets its rotation from the server through an inline CSS variable, --tilt, which
the stylesheet uses in a rotate transform. The whole note links to the loan with back=wall. The tape
is decorative and hidden from screen readers, while the lender's name is visually hidden but still
read aloud.
:::
