---
title: Configurazione delle impostazioni del negozio
---

Le Impostazioni del Negozio sono il punto centrale per configurare l'identità, la localizzazione, il branding e le preferenze operative del tuo negozio. Vai su **Impostazioni > Impostazioni del Negozio** per iniziare.

![Scheda generale delle impostazioni del negozio](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Scheda Generale

La scheda **Generale** contiene le impostazioni di identità principali del tuo negozio.

### Identità del Negozio

- **Nome Negozio** — Il nome visualizzato nei titoli delle pagine, nelle email e nell'intestazione dell'area di amministrazione.
- **Slogan** — Una breve descrizione del tuo negozio, utilizzata per SEO e condivisione sui social.
- **URL del Sito** — L'indirizzo web pubblico del tuo negozio. Viene utilizzato nelle email, nella generazione della sitemap e nella creazione di link.
- **URL dello storefront headless** — Solo per i negozi i cui clienti acquistano su un sito separato connesso tramite l'API Spwig. Inserisci l'indirizzo di quel sito, ad esempio `https://shop.example.com`. Quando i clienti richiedono un reset della password lì, il link nell'email aprirà quel sito. Lascialo vuoto se i clienti acquistano sul tuo storefront Spwig.

### Informazioni di Contatto

- **Email di Contatto** — Riceve le notifiche degli ordini e viene visualizzata nelle comunicazioni con i clienti.
- **Numero di Telefono** — Numero di telefono di supporto facoltativo visualizzato nel footer e nelle email.

### Indirizzo Aziendale

Inserisci il tuo indirizzo completo (via, città, provincia/stato, codice postale, paese). Viene utilizzato per:
- Calcoli dell'origine di spedizione
- Calcoli delle tasse
- Requisiti legali e fatture

## Branding

### Logo

Carica il logo del tuo negozio (consigliati PNG o SVG, ~200x50px con sfondo trasparente). Il logo appare in:
- L'intestazione dello storefront
- I modelli di email
- Il pannello di amministrazione

### Favicon

Carica una favicon quadrata (ICO o PNG, 32x32px). Appare come:
- Icona della scheda del browser
- Icona dei segnalibri
- Icona della schermata home mobile

## Localizzazione

### Lingua Predefinita

Scegli la lingua principale del tuo negozio tra 10 opzioni supportate:

| Lingua | Codice |
|----------|------|
| Inglese | en |
| Spagnolo | es |
| Francese | fr |
| Tedesco | de |
| Portoghese | pt |
| Giapponese | ja |
| Cinese Semplificato | zh-hans |
| Cinese Tradizionale | zh-hant |
| Russo | ru |
| Arabo | ar |

La lingua predefinita controlla la lingua dell'interfaccia di amministrazione e il fallback per i contenuti dello storefront.

### Fuso Orario

Seleziona il fuso orario del tuo negozio per timestamp accurati degli ordini, promozioni programmate e reportistica.

### Valuta

- **Valuta Predefinita** — La valuta principale per prezzi e contabilità.
- **Multi-Valuta** — Attiva per consentire ai clienti di visualizzare i prezzi nella loro valuta preferita con conversione automatica utilizzando tassi di cambio in tempo reale.

Configura valute aggiuntive in **Impostazioni > Impostazioni del Negozio > Valuta**.

## Impostazioni E-Commerce

### Checkout Ospite

Consenti acquisti senza creare un account:
- Flusso di checkout più rapido
- Meno attrito per gli acquirenti alla prima volta
- Raccolta di meno dati sui clienti

### Momento di Creazione Account

Controlla quando i clienti vengono invitati a creare un account:

| Opzione | Descrizione |
|--------|-------------|
| **Dopo l'Acquisto (Consigliato)** | Invita alla creazione dell'account dopo un ordine riuscito — sfrutta la buona volontà post-acquisto per la migliore conversione |
| **Durante il Checkout** | Crea un account prima che il pagamento venga elaborato |
| **Prima del Checkout** | Richiedi un account prima dello shopping (non consigliato — riduce la conversione) |

Puoi anche impostare un **Messaggio di Creazione Account** personalizzato per spiegare i vantaggi della registrazione.

### Predefiniti Inventario

- **Traccia Inventario** — Attiva il tracciamento delle scorte globalmente
- **Soglia Scorte Basse** — Livello di scorte al quale vengono inviate avvisi di scorte basse all'email di amministrazione (predefinito: 10 unità)

### Intelligenza Inventario

![Card Intelligenza Inventario che mostra i campi Lead Time di Riordino Predefinito, Moltiplicatore di Scorta di Sicurezza, Finestra di Calcolo della Velocità, Consenti Ordini in Ritardo Predefinitamente e Frequenza Avviso Scorte Basse](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Queste impostazioni regolano i calcoli automatici di riordino, scorta di sicurezza e velocità di vendita, e controllano come vengono gestite le situazioni di esaurimento scorte e scorte basse.

- **Lead Time di Riordino Predefinito (Giorni)** — Quanti giorni ci vogliono tipicamente per ricevere il rifornimento dal tuo fornitore una volta effettuato un ordine (predefinito: 14).

La previsione utilizza questo dato per segnalare i prodotti che necessitano di riordino *adesso* per evitare un esaurimento delle scorte prima che arrivi il nuovo stock.
- **Moltiplicatore di Scorta di Sicurezza** — Un cuscinetto applicato oltre la domanda prevista per assorbire picchi di vendite o ritardi del fornitore.

Ad esempio, un moltiplicatore di `1.5` incorpora un cuscinetto del 50% sopra la tua scorta di sicurezza calcolata; `2.0` la raddoppia.

Aumenta questo valore per i prodotti in cui l'esaurimento è costoso (best seller, articoli stagionali); riducilo per lo stock a lento movimento che non vuoi sovrordinare.
- **Finestra di Calcolo della Velocità (Giorni)** — La finestra di retrospettiva che Spwig utilizza per calcolare la velocità di vendita di ciascun prodotto, che a sua volta guida le suggerimenti di riordino e le cifre dei giorni di scorta (predefinito: 30).

Una finestra più breve reagisce più rapidamente ai recenti cambiamenti della domanda; una finestra più lunga attenua i picchi stagionali in modo che una singola settimana intensa non distorca la previsione.
- **Consenti Ordini su Commessa di Default** — L'impostazione predefinita di ordini su commessa applicata ai prodotti appena creati (disattivata di default).

Ogni prodotto può comunque sovrascriverla individualmente sulla propria pagina prodotto, e i prodotti esistenti mantengono l'impostazione che già hanno — la modifica di questa voce cambia solo il default con cui i nuovi prodotti iniziano, non aggiorna retroattivamente il tuo catalogo.
- **Frequenza Avvisi Scorte Basse** — Con quale frequenza la tua app mobile Spwig viene notificata sulle scorte basse: **In tempo reale** invia una notifica push nel momento in cui un prodotto supera la sua soglia di scorta bassa; **Riepilogo Giornaliero** e **Riepilogo Settimanale** invece inviano una singola notifica push che riassume tutti i prodotti attualmente con scorte basse secondo tale pianificazione.

Questa impostazione ha effetto solo quando **Avvisi Scorte Basse** (Impostazioni Email, di seguito) è abilitato — con gli avvisi disattivati, nessuna notifica viene inviata a nessuna frequenza.

### Documenti e Fatturazione

![Card Documenti e Fatturazione che mostra i campi Partita IVA / Numero IVA, Testo piè di pagina fattura, Testo piè di pagina bolla di accompagnamento e Larghezza logo documento compilati con valori di esempio](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Questi campi popolano le fatture e le bolle di accompagnamento che Spwig genera per gli ordini — ad esempio quando un commerciante scarica o invia via email una fattura PDF, o stampa una bolla di accompagnamento per una spedizione.

- **Partita IVA / Numero IVA** — Il tuo numero di identificazione fiscale aziendale. Stampato sulle fatture generate affinché soddisfino i requisiti di documentazione fiscale locale.
- **Testo piè di pagina fattura** — Testo libero mostrato in fondo a ogni fattura generata. Usi comuni: condizioni di pagamento ("Pagamento dovuto entro 30 giorni"), un messaggio di ringraziamento o i dettagli del bonifico bancario.
- **Testo piè di pagina bolla di accompagnamento** — Testo libero mostrato in fondo a ogni bolla di accompagnamento generata. Usi comuni: istruzioni per i resi o una nota per il team di magazzino/fulfillment.
- **Larghezza Logo Documento (px)** — La larghezza del logo del tuo negozio come appare sulle fatture PDF e sulle bolle di accompagnamento generate (predefinito: 200px). L'altezza si scala automaticamente per adattarsi, in modo che le proporzioni del tuo logo siano preservate. L'immagine del logo stessa proviene dal tuo **Logo** (Branding, sopra) — i loghi SVG non vengono disegnati sui documenti PDF, quindi carica una versione PNG o JPG del tuo logo se usi arte vettoriale sul negozio online.

## Impostazioni Email

Configura le impostazioni di consegna delle email in **Impostazioni > Account Email** e **Impostazioni > Modelli Email**. Vedi [Configurazione Email](/help/email-configuration) per i dettagli completi.

Principali impostazioni email disponibili nelle Impostazioni Negozio:

- **Email di Conferma Ordine** — Attiva o disattiva le email di conferma automatiche
- **Email di Notifica Spedizione** — Attiva o disattiva le notifiche di aggiornamento della spedizione
- **Avvisi Scorte Basse** — Invia avvisi all'email amministratore quando lo stock scende sotto la soglia
- **Modalità Consegna Email** — Live (consegna normale), Pausa (sospendi tutte le email) o Solo Log (registra ma non inviare mai)
- **Email di Reindirizzamento Test** — Reindirizza tutte le email in uscita a un singolo indirizzo per i test

## Impostazioni di Sicurezza

### Autenticazione a Due Fattori (2FA)

Controlla se il personale è obbligato a utilizzare l'autenticazione a due fattori:

| Impostazione | Descrizione |
|---------|-------------|
| **Facoltativo** | Il personale può scegliere di abilitare 2FA, ma non è obbligatorio |
| **Consigliato** | Il personale visualizza un prompt che li incoraggia a configurare 2FA |
| **Obbligatorio** | Il personale non può accedere all'area di amministrazione finché 2FA non è abilitato |

- **Periodo di grazia (giorni)** — Numero di giorni di cui il personale dispone per configurare 2FA dopo l'attivazione dell'obbligo
- **Consenti dispositivi fidati** — Consente al personale di saltare la verifica 2FA su dispositivi riconosciuti per un numero di giorni prestabilito

Una volta che un account ha 2FA abilitato, la sola password non è più sufficiente per l'accesso. Finché non viene inserito un codice o non viene utilizzato un dispositivo fidato, l'utente rimane disconnesso ovunque, incluso lo storefront e l'app mobile. Quando qualcuno abilita 2FA, rimane connesso nel browser utilizzato, ma dovrà effettuare nuovamente l'accesso con un codice negli altri browser e nell'app mobile.

Il punto vendita (POS) è l'eccezione: il personale accede a un terminale POS solo con la password, e tale accesso apre esclusivamente il POS, non l'area di amministrazione.

## Consenso ai Cookie

Configura il banner di consenso ai cookie mostrato ai visitatori dello storefront:

- **Consenso ai Cookie Abilitato** — Mostra o nasconde il banner dei cookie
- **Posizione del Banner** — Dove appare il banner sullo schermo (barra inferiore, popup nell'angolo, ecc.)
- **Modalità di Consenso** — Notifica semplice, opt-in o opt-out
- **Titolo e Testo del Banner** — Intestazione e descrizione personalizzabili mostrate ai visitatori
- **Descrizioni delle Categorie** — Descrizioni separate per cookie analitici, di marketing e funzionali

Tutti i campi di testo del banner supportano le traduzioni per gli store multilingue.

## Comunicazioni

La scheda **Comunicazioni** controlla come il tuo store ottiene, conferma e consente ai clienti di gestire il consenso per email e SMS di marketing. Queste impostazioni definiscono la tua postura di conformità legale (GDPR per le email, TCPA per gli SMS), quindi rileggile con il tuo consulente legale prima del lancio — Spwig fornisce i controlli, non i consigli.

![Scheda Comunicazioni che mostra le card Consenso Email Marketing, Preferenze e Disiscrizione e Consenso SMS](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Consenso Email Marketing

- **Abilita Double Opt-In per le Email di Marketing** — Quando è attivo, a un cliente che si iscrive alle email di marketing viene inviata un'email di conferma e deve cliccare il link contenuto al suo interno prima che Spwig gli invii qualsiasi messaggio di marketing. Quando è disattivato, spuntare la casella di opt-in per il marketing è sufficiente di per sé. Abilitato per impostazione predefinita, in linea con le migliori pratiche GDPR.
- **Stato Predefinito di Opt-In per il Marketing** — Lo stato iniziale di opt-in per il marketing applicato ai nuovi account cliente creati. Disattivato per impostazione predefinita (opt-out GDPR), quindi i nuovi clienti iniziano non iscritti alle email di marketing finché non si iscrivono attivamente.

Quando il double opt-in è attivo, l'iscrizione innesca un'email di conferma con un link di verifica. Finché il cliente non lo clicca, viene registrato come iscritto ma non confermato, e le invii di marketing lo saltano — le email transazionali (conferme ordine, aggiornamenti di spedizione, reset password) non sono mai influenzate da questa impostazione.

### Preferenze e Disiscrizione

- **Abilita Centro Preferenze Cliente** — Quando è attivo, i clienti possono gestire le proprie preferenze per email e SMS da una pagina di self-service collegata dalla loro dashboard account. Quando è disattivato, quella pagina e la relativa API di supporto restituiscono non disponibile e il link nella dashboard viene nascosto. I link di disiscrizione con un clic nelle tue email continuano a funzionare in entrambi i casi — quella via d'uscita è richiesta per la conformità e non è influenzata da questa opzione.
- **Raccogli Motivi di Disiscrizione** — Quando è attivo, la pagina di disiscrizione con un clic chiede al cliente un breve motivo prima di confermare: *Ricevo troppe email*, *I contenuti non sono rilevanti per me*, *Non mi sono mai iscritto a questo*, *Non sono più interessato*, o *Altro*. Il motivo selezionato dal cliente viene registrato nella traccia di audit del consenso in modo da poter rivedere i modelli di disiscrizione nel tempo.

### Consenso SMS

- **Richiedi verifica SMS** — Quando attivo (predefinito), il cliente deve verificare il numero telefonico con un codice unico prima che Spwig invii loro qualsiasi SMS, incluso testi di marketing.

Quando disattivato, l'opzione di iscrizione agli SMS è sufficiente da sola per iniziare a inviare.

Questo default è stato impostato su **attivo** per motivi di sicurezza TCPA — disattivalo solo se hai un altro passo di verifica nel flusso di iscrizione.

## Modalità Manutenzione

Abilita la modalità manutenzione per disattivare temporaneamente il tuo negozio:
- Visualizza un messaggio di manutenzione personalizzato ai visitatori
- Puoi collegare una **Pagina di Manutenzione** creata nel Page Builder per un'esperienza di manutenzione completamente personalizzata
- Limita l'accesso agli utenti amministratori
- Utile durante aggiornamenti o migrazioni importanti

## Social Media

Collega i profili social del tuo negozio. Appaiono nel piè di pagina e nei modelli di email:

- **URL Facebook**
- **URL Twitter**
- **URL Instagram**
- **URL LinkedIn**

## Impostazioni SEO

Imposta i tag meta predefiniti utilizzati quando le pagine non hanno le proprie impostazioni SEO:

- **Titolo Meta** — Titolo predefinito della pagina (massimo 60 caratteri)
- **Descrizione Meta** — Descrizione predefinita visualizzata nei risultati di ricerca (massimo 160 caratteri)
- **Parole Chiave Meta** — Parole chiave predefinite separate da virgola

## Impostazioni IVA

Configura la riscossione dell'IVA a **Impostazioni > Impostazioni IVA**:

1. **Metodo di Calcolo** — Per indirizzo di spedizione, indirizzo di fatturazione o posizione del negozio
2. **Aliquote IVA** — Definisci aliquote per regione e classe di prodotto IVA
3. **Visualizzazione Prezzi** — Mostra prezzi con IVA, senza IVA o entrambi

## Suggerimenti

- Imposta correttamente il fuso orario prima di elaborare qualsiasi ordine — influisce su tutti i timestamp e sui report.
- Abilita il checkout come ospite per migliorare i tassi di conversione.
- Compila l'indirizzo aziendale per calcoli precisi di spedizione e tasse.
- Carica sia un logo che un favicon per un'esperienza professionale e marchiata.
- Usa la tempistica di creazione account **Dopo l'acquisto** per ottenere tassi di registrazione migliori.
- Abilita l'enforcement dell'autenticazione a due fattori per il personale per proteggere l'amministrazione del negozio.
- Verifica i flussi email utilizzando l'impostazione **Reindirizzamento Email di Prova** prima di andare in onda.
- Imposta il **Tempo di Riapprovvigionamento Predefinito** per corrispondere al fornitore più lento — la previsione del riapprovvigionamento applica questo singolo valore su tutta la tua gamma, quindi fai attenzione a scegliere i prodotti con il tempo di consegna più lungo.
- Riduci la **Finestra di Calcolo della Velocità** se effettui promozioni o rifornimenti frequenti e vuoi che la previsione reagisca velocemente agli ultimi giorni di vendite; allargala per un'immagine più costante e meno soggetta a picchi della domanda.
- Se attivi **Consenti Ordini in Riapprovvigionamento per Default**, ricorda che imposta solo il punto di partenza per i prodotti creati *dopo* il cambiamento — torna singolarmente sui prodotti esistenti se vuoi attivare gli ordini in riapprovvigionamento su tutta la tua gamma attuale.
- Abbinare **Frequenza Avviso Scorte Basse** alla gestione attiva delle scorte: **In tempo reale** per le gamme a movimento rapido dove ogni rischio di esaurimento deve essere gestito immediatamente, **Riepilogo Giornaliero** o **Riepilogo Setimanale** per evitare la stanchezza degli avvisi su una gamma più ampia.
- Compila la tua **ID Fiscale / Numero Partita IVA** e il testo del piè di pagina prima che vada in onda la tua prima fattura reale a un cliente — entrambi i campi sono vuoti per impostazione predefinita.
- Se il tuo **Logo** è un SVG, carica anche una versione PNG o JPG — **Larghezza Logo Documento** non ha effetto sui PDF perché Spwig non può disegnare l'arte SVG sui fogli di fattura e imballaggio generati.
- Lascia **Abilita Conferma Doppia per le Email di Marketing** attivo a meno che non tu abbia un motivo specifico per disattivarlo — è il default più sicuro per il GDPR e protegge la reputazione del mittente mantenendo gli indirizzi non verificati lontani dalle tue email di marketing.
- Lascia **Stato Predefinito per l'Opzione di Marketing** disattivato.

La pre-verifica del consenso marketing per i nuovi account mina il requisito di opt-in del GDPR, anche se un cliente potrebbe tecnicamente deselezionarlo.
- Non disabilitare **Abilita Centro Preferenze Cliente** solo per semplificare la dashboard dell'account — senza di esso, i clienti possono ancora annullare l'iscrizione a un singolo tipo di messaggio, ma perdono la possibilità di regolare le preferenze (ad esempio, mantenere gli aggiornamenti di spedizione ma eliminare la newsletter).
- Mantieni **Richiedi Verifica SMS** attivo a meno che il flusso di registrazione non confermi già i numeri di telefono in altro modo (ad esempio, un accesso basato su SMS) — l'impostazione esiste specificamente per mantenerti all'interno delle regole TCPA.

## Risoluzione dei problemi

**Le modifiche non vengono visualizzate sul negozio online:**
- Svuota la cache del browser
- Esegui una pulizia della cache dal pannello di amministrazione
- Verifica se la modalità di manutenzione è stata attivata accidentalmente

**Le email non vengono inviate:**
- Verifica le impostazioni del provider email nella Configurazione Email
- Controlla che la **Modalità di Invio Email** sia impostata su **Live**
- Assicurati che l'**Email di Reindirizzamento Test** sia vuota se desideri che le email vengano inviate a destinatari reali

**La conversione delle valute non funziona:**
- Verifica che il provider dei tassi di cambio sia connesso
- Controlla le credenziali API nelle impostazioni dei tassi di cambio
- Prova ad aggiornare i tassi manualmente

**Le email marketing non raggiungono i clienti che hanno effettuato l'opt-in:**
- Controlla se **Abilita Double Opt-In per le Email Marketing** è attivo — in tal caso, il cliente deve fare clic sul link di conferma nell'email di verifica prima che l'invio delle email marketing riprenda
- Chiedi al cliente di controllare la cartella spam/posta indesiderata per l'email di conferma
- Conferma che l'opt-in marketing del cliente è ancora attivo nelle sue preferenze — un clic su annulla iscrizione lo disattiva di nuovo

**I clienti dicono di non riuscire a trovare il centro preferenze:**
- Controlla che **Abilita Centro Preferenze Cliente** sia attivo — quando è disattivato, il link nella dashboard è nascosto e la pagina non è disponibile per progettazione
- Il link di annullamento iscrizione in qualsiasi email marketing funziona sempre indipendentemente da questa impostazione, quindi indirizza i clienti lì come soluzione alternativa