# La logica: regole dei prestiti, foto e test
area: server
summary: loans.py (stato, soldi, validazione), images.py (foto e scontorno facoltativo) e i test automatici.

`app.py` decide **cosa** succede per ogni indirizzo; le **regole** stanno altrove. `loans.py` e
`images.py` sono funzioni Python normali, senza Flask: ricevono dati e restituiscono dati. Per questo
sono facili da leggere, da riusare e soprattutto da **testare**.

## Lo stato di un prestito: calcolato, mai salvato
code: loans.py | DUE_SOON_DAYS = 3 | return "1 day late" if days_late == 1
mark: if days_left < 0: ;; if days_left <= DUE_SOON_DAYS: ;; date.fromisoformat(due_date) - today
app: /loans
highlight: .status-pill
login: fede

Il "semaforo" di ogni prestito viene da queste funzioni.

- `days_until` trasforma il testo `"2026-12-10"` in una data (`date.fromisoformat`) e la sottrae da
  oggi: la differenza tra due date è un `timedelta`, e `.days` sono i giorni (negativi se la data è
  passata).
- `loan_status` restituisce `"ok"`, `"due_soon"` (entro 3 giorni, `DUE_SOON_DAYS`) o `"overdue"`.
  Senza scadenza è sempre `"ok"`.
- `status_label` scrive la frase per le persone: "Due in 2 days", "Due tomorrow", "47 days late",
  con singolare e plurale giusti.

Il template usa lo stato come **classe CSS** (`status-overdue` è rossa) e la frase come testo: il
colore non è l'unico modo di capire lo stato (accessibilità).

:::paradigma
**Funzioni pure**: lo stesso input dà sempre lo stesso output, e non toccano niente fuori da sé.
`today` è un **parametro** invece di essere letto dentro la funzione: così nei test possiamo passare
qualunque data e controllare il risultato.
:::

:::orale
loan_status and status_label compute the traffic light of a loan from its due date and today's date.
They are pure functions: today is a parameter, so tests can use any date. The status is never stored,
so it is always correct.
:::

## I soldi: dal testo ai centesimi
code: loans.py | MAX_QUANTITY = 999 | return f"€{cents // 100}.{cents % 100:02d}"
mark: .replace(",", ".") ;; re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", cleaned) ;; round(float(cleaned) * 100) ;; cents % 100:02d
app: /loans/new
login: fede

L'utente può scrivere l'importo in tanti modi: `12,50`, `€ 7.05`, `12`. `parse_amount` lo trasforma in
un intero di centesimi.

1. Toglie il simbolo dell'euro e gli spazi, e cambia la virgola italiana in punto.
2. `re.fullmatch` controlla che **tutto** il testo sia "cifre, e facoltativamente un punto con una o
   due cifre". `abc`, `12.555` o `-5` non passano e la funzione restituisce `None`.
3. `round(float(...) * 100)` converte in centesimi: il `round` corregge i piccoli errori dei decimali
   (12,50 € = `1250`).
4. Rifiuta zero e importi oltre un milione (`MAX_AMOUNT_CENTS`).

`format_money` fa il contrario: `1250 // 100` (divisione intera) dà gli euro, `1250 % 100` (resto) i
centesimi, e `:02d` scrive sempre due cifre: `€12.50`, non `€12.5`.

:::orale
parse_amount accepts formats like "12,50" or "€ 7.05", checks the whole text with a regular
expression and returns cents as an integer, or None if invalid. Integers avoid floating point
errors. format_money turns cents back into text with integer division and modulo.
:::

## Validare il modulo: cosa
code: loans.py | def validate_loan_form | errors["category"] = "Choose object or money."
mark: values = { ;; if values["category"] == "object": ;; re.fullmatch(r"[0-9]+", quantity) ;; elif values["category"] == "money":
app: /loans/new
highlight: .category-fields
login: fede

`validate_loan_form` riceve il modulo, gli id dei miei amici e la data di oggi, e restituisce **due**
cose: `values` (i valori puliti, pronti per l'`INSERT`) ed `errors` (`{campo: messaggio}`). In Python
una funzione può restituire una **tupla**: `return values, errors`, e chi la chiama scrive
`values, errors = validate_loan_form(...)`.

- `values` parte con tutti i campi a `None`: alla fine contiene esattamente le colonne della tabella.
  `or None` trasforma una stringa vuota in `None`, cioè NULL nel database.
- **Oggetto**: titolo obbligatorio, al massimo 60 caratteri; quantità vuota = 1, poi solo cifre
  (`re.fullmatch(r"[0-9]+", ...)`), tra 1 e 999.
- **Soldi**: l'importo passa da `parse_amount`; il motivo è facoltativo (se manca, il titolo è
  "Money").
- Una categoria diversa da queste due (qualcuno che manomette il modulo) dà errore.

:::trappola
"Perché `re.fullmatch` e non `str.isdigit()`?" Perché `isdigit()` accetta anche caratteri come `²`,
che sono "cifre" per Unicode ma `int()` non sa leggere: il server andrebbe in errore. Il commento nel
codice lo spiega.
:::

:::orale
validate_loan_form returns a tuple: the clean values ready for the database and a dictionary of
errors. For objects it checks the title and a quantity between 1 and 999, for money it parses the
amount into cents. Any other category is rejected.
:::

## Validare il modulo: chi e quando
code: loans.py | # Who: one of my friends, or just a name | return values, errors
mark: elif int(friend_id) not in friend_ids: ;; if date.fromisoformat(values["due_date"]) < today: ;; except ValueError:
app: /loans/new
highlight: fieldset.field
login: fede

- **Chi**: o un nome scritto a mano (al massimo 40 caratteri), o un amico. Per l'amico non basta che
  l'id sia un numero: deve essere **tra i miei amici** (`friend_ids` arriva dalla rotta). Il menu nel
  modulo mostra solo gli amici, ma il server non si fida del browser: qualcuno potrebbe mandare un id
  qualsiasi.
- **Quando**: la scadenza è facoltativa, ma non può essere nel passato. `date.fromisoformat` solleva
  `ValueError` se la data non è valida (per esempio `2026-02-31`): lo catturiamo con `try`/`except` e
  diamo un messaggio invece di un errore del server.
- **Nota**: al massimo 200 caratteri.

:::paradigma
**Non fidarti mai del client.** Tutto quello che arriva dal browser si può modificare. Il JavaScript
controlla per comodità dell'utente; il server controlla per sicurezza e correttezza.
:::

:::orale
The borrower is either a typed name or one of my friends: the server checks the id is really in my
friend list, because the browser can be bypassed. The due date is optional but cannot be in the past,
and an invalid date raises ValueError, which we turn into a field error.
:::

## Preparare un prestito per la pagina
code: loans.py | STATUS_ORDER = { | loan["due_date"] or "9999-12-31", > ))
mark: loan = dict(row) ;; loan["i_lent"] = loan["lender_id"] == me_id ;; sorted(loans, key=lambda loan: (
app: /loans
highlight: .loan-list
login: fede

- `describe_loan` trasforma una riga del database in un dizionario per il template, e aggiunge i
  campi calcolati: `i_lent` e `i_borrowed` (sono io chi presta o chi riceve?), stato e frase, il nome
  dell'**altra persona** (se presto io, chi l'ha ricevuto; altrimenti chi me l'ha prestato),
  l'importo come testo.
- `sort_open_loans` ordina con una **chiave a tupla**: Python confronta prima il primo elemento
  (l'ordine dello stato: in ritardo 0, in scadenza 1, ok 2), e a parità il secondo (la data). I
  prestiti senza scadenza usano `"9999-12-31"`, quindi finiscono in fondo.
- `lambda loan: (...)` è una **funzione anonima** di una riga, passata a `sorted` come chiave.

:::orale
describe_loan converts a row into a dictionary and adds computed fields: whether I lent it, the
status, the label and the other person's name. sort_open_loans sorts with a tuple key, first by status
so late loans come first, then by due date, with loans without a date at the end.
:::

## Le foto: controllare, rimpicciolire, salvare
code: images.py | def save_photo | return filename, False
mark: if extension not in ALLOWED_EXTENSIONS: ;; image = Image.open(file_storage.stream) ;; ImageOps.exif_transpose(image) ;; image.thumbnail((MAX_SIDE, MAX_SIDE)) ;; name = uuid.uuid4().hex
app: /loans/new
highlight: .photo-drop
login: fede

`save_photo` riceve il file caricato e restituisce `(nome_del_file, scontornata)`.

1. **Estensione**: solo jpg, jpeg, png, webp. È un primo filtro, ma un nome si può falsificare…
2. …quindi la **vera prova**: aprire il file con **Pillow** (la libreria per le immagini). Se non è
   un'immagine, Pillow solleva un errore e noi lanciamo `PhotoError` con un messaggio per l'utente.
3. `exif_transpose`: i telefoni salvano la rotazione come un'etichetta nascosta; la applichiamo,
   così la foto non esce coricata.
4. `thumbnail((800, 800))`: rimpicciolisce mantenendo le proporzioni. Le foto dei telefoni pesano
   diversi MB, a noi bastano 800 pixel.
5. Prova a togliere lo sfondo (prossimo passo). Se ci riesce salva un **WebP** trasparente,
   altrimenti un **JPEG** normale.
6. Il nome del file è **casuale** (`uuid4`): niente conflitti tra due foto, e l'utente non sceglie
   mai un percorso sul nostro disco.

:::nota
Risalvare l'immagine con Pillow cancella anche i dati EXIF, compresa la **posizione GPS** dove è
stata scattata: un piccolo regalo alla privacy.
:::

:::orale
save_photo checks the extension, then opens the file with Pillow, which is the real test that it is
an image. It applies the phone's rotation, shrinks it to 800 pixels, tries to remove the background
and saves it under a random uuid name: WebP with transparency if the cut-out worked, JPEG otherwise.
:::

## Una libreria facoltativa: lo scontorno
code: images.py | def remove_background | return ImageOps.expand
mark: if not REMBG_AVAILABLE: ;; if _rembg_session is None: ;; except Exception: ;; box = result.getbbox()
app: /loans/1
highlight: .detail-picture
login: fede

Lo scontorno usa **rembg**, una libreria con un piccolo modello di intelligenza artificiale. È
**facoltativa**: in cima al file proviamo a importarla dentro un `try`; se manca, `REMBG_AVAILABLE`
è `False` e l'app funziona lo stesso (la foto compare in una cornice bianca).

- `global _rembg_session` e `if _rembg_session is None`: il modello è lento da caricare, quindi lo
  carichiamo **una volta sola**, alla prima foto, e poi lo riusiamo.
- `except Exception: return None`: qualunque problema del modello non deve rompere il salvataggio.
  Torniamo alla foto normale.
- `getbbox()` trova il rettangolo che contiene l'oggetto; ritagliamo lo spazio vuoto e lasciamo un
  margine trasparente di 24 pixel (`ImageOps.expand`). Sul bordo trasparente il CSS disegna il
  contorno bianco dell'adesivo.

:::paradigma
**Degradazione elegante** (*graceful degradation*): una funzione in più quando c'è, nessun danno
quando manca. Era un anti-obiettivo del progetto: "l'app non parte sul PC della prof per una
dipendenza facoltativa".
:::

:::trappola
"Perché catturate anche `SystemExit` all'import?" Se rembg è installato senza il suo componente
`cpu`, invece di un `ImportError` chiama `sys.exit()`, che fermerebbe tutta l'app. Lo catturiamo, e
c'è un test apposta (`test_app_starts_when_rembg_exits_on_import`).
:::

:::orale
Background removal uses rembg, an optional library. We import it inside a try block: if it is
missing, the app still works and shows the photo in a frame. The AI model is loaded once, on first
use. Any error falls back to the normal photo, and the result is cropped around the object.
:::

## I test: un'app finta per ogni test
code: tests/conftest.py | from app import create_app | return AuthActions(client)
mark: db_fd, db_path = tempfile.mkstemp(suffix=".sqlite") ;; init_db() ;; return app.test_client() ;; def register(self, username="fede", password="password123"):

Il progetto ha **69 test automatici** che si lanciano con `pytest`. `conftest.py` prepara gli
strumenti comuni, le **fixture**: pytest le passa da solo a ogni test che le chiede per nome.

- `app`: un'app nuova, con un database in un **file temporaneo** creato da zero. I test non toccano
  mai i dati veri e non si influenzano tra loro. Dopo `yield` (cioè finito il test) il file viene
  cancellato.
- `client`: un **browser finto** (`app.test_client()`) che manda richieste all'app senza avviare il
  server: `client.get("/wall")`, `client.post("/login", data={...})`.
- `auth`: un piccolo aiutante per registrare, entrare e uscire.

:::oltre
Il testing non è nelle slide, ma la guida al progetto lo mette nel voto della qualità del codice
("formattato, commentato, documentato, testato, sicuro", p. 2).
:::

:::orale
We have 69 automated tests run with pytest. conftest.py defines fixtures: a fresh app with a temporary
database for every test, a test client that acts like a browser without a real server, and a helper
to register and log in.
:::

## Un test vero: la regola della privacy
code: tests/test_wall_detail.py | def test_friend_of_both_can_open_a_wall_loan | assert client.get("/loans/1").status_code == 404
mark: assert response.status_code == 200 ;; assert "Mark as returned" not in page ;; assert client.post("/loans/1/return").status_code == 403 ;; assert client.get("/loans/1").status_code == 404

Ogni test segue lo stesso schema: **prepara** i dati, **esegui** una richiesta, **controlla** il
risultato con `assert`. Se un `assert` è falso, il test fallisce e pytest dice quale riga.

Questi quattro test difendono la regola dei permessi:
- un amico di entrambi **può aprire** il prestito dal Wall (200) ma **non vede** il bottone
  "Mark as returned";
- se prova lo stesso a chiuderlo con una richiesta diretta, riceve **403**;
- chi è amico di uno solo dei due riceve **404**.

Gli altri file seguono le aree: `test_auth.py`, `test_loans.py`, `test_friends.py`, `test_wall.py`,
`test_images.py`, `test_loan_helpers.py` (le funzioni pure, con molti casi in una volta grazie a
`@pytest.mark.parametrize`), `test_review_fixes.py` (i casi limite trovati in revisione).

:::orale
Each test arranges data, sends a request with the test client and asserts the result. These tests
protect the visibility rule: a friend of both people can open a wall loan but cannot return it, they
get 403, and a friend of only one person gets 404.
:::
