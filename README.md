# Prestami: la guida interattiva

Una guida che spiega **tutto il codice di Prestami**, pensata per prepararsi all'orale di Lab of Web
Technologies. A sinistra c'è il codice vero, con le righe importanti evidenziate. A destra c'è l'app
vera, che gira dentro un telefono e mostra la pagina di cui si sta parlando. Per ogni argomento trovi
la frase da dire all'orale **in inglese**.

Se usate un agente AI (Claude Code, Codex, Cursor…), dategli questa cartella e scrivete:
**"Leggi AGENTS.md, installa e avvia la guida"**. Fa tutto da solo.

## Avviarla a mano

Serve **Python 3.10 o più recente** (`python3 --version` su Mac, `py --version` su Windows).

**Mac / Linux**

```bash
cd guida-animata
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python guida.py
```

**Windows (PowerShell)**

```powershell
cd guida-animata
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python guida.py
```

Si apre il browser su **http://127.0.0.1:5055/guida/**. Per fermarla: `Ctrl+C` nel terminale.
Le volte successive bastano due comandi: attivare `.venv` e `python guida.py`.

## Come si usa

In alto ci sono **quattro modalità** (anche con i tasti 1-4):

| Modalità | A cosa serve |
|---|---|
| **1 · Percorso** | I capitoli, uno dopo l'altro. Ogni passo mostra un pezzo di codice, cosa fa, il giro della richiesta (browser → JavaScript → Flask → Python → database → Jinja) e la frase per l'orale. Frecce ← → per andare avanti e indietro. |
| **2 · Dal vivo** | Usa l'app nel telefono: per ogni tocco vedi la richiesta HTTP, quale funzione di `app.py` l'ha gestita, ogni query SQL con la riga che l'ha eseguita, il template usato e la risposta. |
| **3 · Mappa** | Tutti i file del progetto. Clicca un file per leggerlo, cerca una parola, apri il passo della guida che ne parla. Il pannello a destra elenca gli argomenti del corso con le pagine delle slide. |
| **4 · Interrogazione** | Circa 40 domande probabili all'orale. Pensa alla risposta, premi Spazio per vederla, poi S (la sapevo) o R (da ripassare). Il filtro "Da ripassare" ripropone solo quelle sbagliate. |

Il filtro **Area** (in alto) mostra solo i capitoli di una persona: *Dati* (database e query),
*Interfaccia* (HTML e CSS), *Server* (Flask, logica, JavaScript, test). Ognuna studia bene la sua
area, ma i capitoli **Prima di tutto**, **Sicurezza** e **Il viaggio completo** sono per tutte.

Il pulsante **Ripristina dati** rimette i prestiti di esempio com'erano, dopo che avete provato l'app.
Si entra come `fede`, `giulia`, `marco`, `sara` o `luca`, password `password123`; la guida fa il login
da sola quando serve.

I progressi (passi visti, domande sapute) restano salvati nel browser.

## I capitoli

| # | Capitolo | Area |
|---|---|---|
| 0 | Prima di tutto: come è fatto il progetto | tutte |
| 1 | I dati: il database e le query | Dati |
| 2 | Il server: Flask, rotte e sessioni | Server |
| 3 | La logica: regole, foto e test | Server |
| 4 | Le pagine: HTML semantico e template Jinja | Interfaccia |
| 5 | Lo stile: CSS, layout e responsive | Interfaccia |
| 6 | L'interattività: JavaScript nel browser | Server |
| 7 | La sicurezza, tutta in un capitolo | tutte |
| 8 | Il viaggio completo: "Mark as returned" dal bottone al database | tutte |

Ogni passo indica **file e righe** precise: se la prof chiede "dov'è questa cosa?", sapete rispondere
"in `app.py`, la funzione `get_visible_loan`" e spiegare cosa fa. I riquadri colorati dicono anche se
l'argomento è **nelle slide del corso** (con mazzo e pagina) o **oltre le slide** (da saper spiegare
comunque, perché lo usiamo).

## Comandi utili

```bash
python guida.py --port 5056     # se la porta 5055 è occupata
python guida.py --reset         # ricrea i dati di esempio, poi parte
python guida.py --no-browser    # non apre il browser
python guida.py --check         # controlla che ogni capitolo punti a righe di codice vere
python -m pytest                # i test della guida
```

## Com'è fatta (in breve)

- `prestami/` è una **copia** dell'app (commit scritto in `prestami/SNAPSHOT.txt`). Non va modificata
  qui: si aggiorna con `python tools/sync_prestami.py <cartella-di-prestami>`.
- `contenuti/` contiene tutti i testi, in Markdown: un file per capitolo, più `domande.md` (le domande
  dell'orale) e `argomenti.md` (gli argomenti del corso). Ogni passo dice quale codice mostrare con
  `code: file | prima riga | ultima riga`, usando il **testo** delle righe e non i numeri, così resta
  giusto anche se il codice cambia. `--check` segnala subito un riferimento rotto.
- `guida.py` avvia un solo server: l'app a `/`, la guida a `/guida`. Stesso indirizzo, così la guida
  può guidare e osservare il telefono. Il modo "Dal vivo" ascolta le richieste dell'app senza
  modificarne il codice.
- `static/` è l'interfaccia della guida (HTML, CSS e JavaScript senza librerie).
