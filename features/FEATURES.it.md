# Spwig Features

> 270 caratteristiche · 20 categorie. Ogni voce è derivato da capacità verificate dal codice. Generato automaticamente dal codice sorgente di Spwig.

## Categorie

- [Catalogo Prodotto](#catalogo-prodotto) (18)
- [Configuratore prodotto 3D](#configuratore-prodotto-3d) (3)
- [Carrello e checkout](#carrello-e-checkout) (19)
- [Pagamenti](#pagamenti) (13)
- [Ordini e resi](#ordini-e-resi) (8)
- [Spedizione e smistamento](#spedizione-e-smistamento) (10)
- [Punto vendita](#punto-vendita) (21)
- [Abbonamenti e ricorrenti](#abbonamenti-e-ricorrenti) (7)
- [Analisi clienti](#analisi-clienti) (13)
- [Marketing e crescita](#marketing-e-crescita) (42)
- [Email e comunicazioni](#email-e-comunicazioni) (10)
- [Blog & Contenuti](#blog-contenuti) (12)
- [Progettazione & Negozio](#progettazione-negozio) (16)
- [Costruttore di Pagine](#costruttore-di-pagine) (10)
- [Libreria Media](#libreria-media) (5)
- [Cerca e Scopri](#cerca-e-scopri) (6)
- [Internazionalizzazione](#internazionalizzazione) (12)
- [Commercio Agente](#commercio-agente) (6)
- [Azienda e Sicurezza](#azienda-e-sicurezza) (7)
- [Piattaforma e Amministrazione](#piattaforma-e-amministrazione) (32)

## Catalogo Prodotto

- **Avvisi di Rientro in Magazzino** — I clienti si iscrivono a prodotti esauriti e vengono notificati una volta quando il prodotto torna disponibile.
- **Prodotti Prenotabili** — Vendi appuntamenti, corsi, noleggi ed eventi con verifiche di disponibilità, prenotazioni di slot, conferme, riprogrammazioni, cancellazioni, liste d'attesa e inviti al calendario.
- **Campi personalizzati** — Definisci e organizza campi dati aggiuntivi, raggruppati per tipo di record, su prodotti, categorie, ordini e profili clienti.
- **Configurazione personalizzazione** — I commercianti contrassegnano i prodotti come personalizzabili e definiscono le superfici di stampa, le dimensioni, i modelli, i clipart, i font e le impostazioni dell'editor.
- **Prezzi per i costi di design** — Il costo del design viene calcolato in base alle superfici utilizzate, ai caricamenti di immagini, ai clipart e al testo, e viene aggiunto al prezzo del carrello.
- **Prodotti Digitali** — Consegna i file acquistati tramite URL firmati con verifiche di proprietà, scadenza, frequenza e numero di download, mantenendo gli asset a pagamento in archiviazione privata.
- **Carte Regalo** — Emitte carte regalo prepagate all'acquisto, le riscatta contro gli ordini, le utilizza come metodo di pagamento al checkout e rimborsa i saldi non utilizzati quando un ordine viene rimborsato.
- **Gestione Chiavi di Licenza** — Genera e provisiona in blocco le chiavi di licenza, applica limiti di attivazione dispositivo e scadenze, sincronizza lo stato con i provider esterni e invia webhook di licenza.
- **Routing di Adempimento Multi-Magazzino** — Assegna ogni riga d'ordine a uno o più magazzini in base a regione, priorità, prossimità e scorte disponibili.
- **Inventario Multi-Magazzino** — Traccia e regola le scorte in più magazzini con allocazione, adempimento, trasferimenti, accantonamenti per danni, riconteggi e resi a scorte vendibili.
- **Studio di design online** — I clienti personalizzano i prodotti in un editor canvas del negozio utilizzando testo, immagini caricate, clipart e font su superfici configurate.
- **File di adempimento pronti per la stampa** — Il design di ogni ordine viene bloccato in uno snapshot immutabile e reso in grafica pronta per la stampa per la produzione, con la possibilità di ri-renderizzare in blocco eventuali elementi saltati.
- **Dipendenze e Vincoli di Prodotto** — Blocca l'acquisto di un prodotto finché l'acquirente non possiede un prerequisito richiesto tramite acquisto a pagamento, licenza attiva o carrello corrente.
- **Cestino e ripristino** — I campi e i gruppi eliminati vengono spostati in un cestino dove possono essere ripristinati o rimossi definitivamente quando non sono più necessari.
- **Design salvati e bozze del carrello** — I clienti salvano i propri design e portano una bozza validata di sette giorni dall'editor al carrello.
- **Prenotazione Scorte** — Mantiene le scorte in riserva temporaneamente dall'aggiunta al carrello fino al checkout, in modo che gli articoli non vengano venduti in eccesso mentre un cliente sta acquistando.
- **Visualizzazione campi in vetrina** — Mostra i campi personalizzati selezionati agli acquirenti, raggruppati e formattati per la visualizzazione, con controllo della visibilità in vetrina per gruppo e per campo.
- **Inserimento campi con validazione** — I valori inseriti vengono convertiti e verificati in base al tipo e alle regole di ciascun campo, applicando il valore predefinito della definizione quando non è impostato alcun valore.

## Configuratore prodotto 3D

- **Risorse di modelli e texture 3D** — Carica e gestisci file di modelli 3D alternativi e immagini di texture e associali alle opzioni di configurazione di un prodotto.
- **Visualizzatore di prodotti 3D** — Mostra un prodotto come modello 3D interattivo con camera, illuminazione, ambiente, ombre, rotazione automatica e visualizzazione in realtà aumentata.
- **Configuratore di prodotti 3D in tempo reale** — Gli acquirenti selezionano le opzioni di configurazione e il modello 3D si aggiorna in tempo reale: colori, materiali, finitura superficiale, parti sostituite e parti mostrate/nascoste.

## Carrello e checkout

- **Checkout Canale Agente (UCP)** — Un agente esterno può aprire e annullare una sessione di checkout verificata a partire da voci di riga e dati dell'acquirente forniti.
- **Checkout Prenotazioni** — Le righe del carrello per prodotti di prenotazione diventano record di prenotazione confermati al momento dell'effettuazione dell'ordine.
- **Raccomandazioni e Prodotti Visualizzati di Recente** — Un carrello vuoto mostra sezioni di raccomandazioni etichettate: visualizzati di recente, correlati, in saldo, in tendenza e alternative in evidenza.
- **Checkout** — Una sessione di checkout raccoglie indirizzi, spedizione e pagamento, ricalcola i totali, verifica la prontezza dell'ordine e converte il carrello in un ordine sotto lock.
- **Checkout e Effettuazione Ordine** — Gli acquirenti passano dal carrello a un ordine effettuato con totali ricalcolati, allocazione delle scorte sotto lock e retry automatico o pulizia dei tentativi non pagati.
- **Pagamento con Carta Regalo e Portafoglio** — I pagamenti con carta regalo e portafoglio sono trattenuti contro il checkout e compensano l'importo dovuto, mentre i provider di pagamento vengono filtrati per quelli validi per destinazione, valuta e importo.
- **Pagamento con Carta Regalo e Portafoglio** — I saldi delle carte regalo e del credito negozio vengono trattenuti sull'importo dovuto e saldano l'ordine senza addebito tramite gateway se coprono il totale.
- **Checkout Ospite** — I clienti possono completare l'acquisto senza un account utilizzando indirizzi di spedizione e fatturazione temporanei salvati nella sessione.
- **Checkout Ospite** — Gli acquirenti possono completare un acquisto senza un account, crearne facoltativamente uno durante il checkout e visualizzare comunque la conferma del proprio ordine.
- **Selezione Metodo di Pagamento** — Vengono offerti solo i provider di pagamento validi per il paese, la valuta e l'importo dell'acquirente, e quello scelto viene salvato nel checkout.
- **Carrelli di Sessione e Utente** — I carrelli anonimi vengono uniti all'account del cliente al login, con carrelli duplicati corretti e righe riprezzate quando cambia la valuta operativa.
- **Spedizione al Checkout** — I clienti inseriscono un indirizzo di consegna e scelgono tra i metodi di spedizione disponibili con tariffe e stime di consegna regolate da regole.
- **Calcolo Spedizione** — I metodi di spedizione idonei vengono elencati per il carrello e la destinazione, con costi regolati da regole e promozioni e date di consegna stimate.
- **Carrello Acquisti** — I clienti possono aggiungere, aggiornare e rimuovere qualsiasi tipo di prodotto — inclusi bundle, configurabili, prenotazioni, carte regalo e abbonamenti — e svuotare o modificare le righe rilascia le scorte in riserva.
- **Tasse e Totali Ordine** — L'ordine mostra un dettaglio delle tasse basato sulla giurisdizione e un totale corrente corretto per la destinazione di fatturazione.
- **Calcolo Tasse** — Le tasse sono calcolate per riga e sulla spedizione in base alla geografia di destinazione e alla priorità, con aliquote composte e preset regionali con un clic come l'IVA UE.
- **Applicazione Buoni Sconto** — I clienti possono applicare e rimuovere codici sconto, con regole applicate per valuta, limiti per cliente, combinazione, articoli in saldo e importo minimo dell'ordine.
- **Utilizzo Coupon** — I codici sconto applicati vengono rivalutati rispetto ai limiti di utilizzo e ai limiti per cliente alla creazione dell'ordine, con conteggio atomico degli utilizzi.
- **Liste dei Desideri** — I clienti mantengono più liste dei desideri nominate con priorità, note e avvisi di disponibilità, condividono quelle pubbliche tramite URL e spostano gli articoli nel carrello.

## Pagamenti

- **3DS / Autenticazione Forte del Cliente** — Completare i flussi di azione del cliente 3DS/SCA e portare il pagamento al suo stato finale.
- **Pulizia Ordini Abbandonati** — Annullare automaticamente gli ordini abbandonati non pagati una volta che il provider conferma la chiusura e rilascia le scorte trattenute e le autorizzazioni di pagamento.
- **Checkout Ospitato e Integrato** — Creare un checkout neutrale rispetto al provider, avviare i pagamenti sul provider scelto e segnalare al commerciante i fallimenti di caricamento dell'SDK.
- **Pagamento con Wallet al Checkout** — I clienti possono applicare il saldo del proprio wallet durante il checkout, con blocchi che riservano i fondi fino al pagamento dell'ordine e li rilasciano se il checkout viene abbandonato.
- **Analisi dei Pagamenti** — Visualizzare le prestazioni dei pagamenti filtrate per data con metriche per provider, ricavi nel tempo e ripartizioni per stato e metodo.
- **Provider di Pagamento** — Collegare account dei provider, verificare le credenziali e offrire i provider idonei al checkout in base al paese di spedizione.
- **Metodi di Pagamento per Paese** — Sincronizzare i metodi di pagamento disponibili per paese dal provider e abilitarli o disabilitarli selettivamente.
- **Rimborsi sul Wallet** — I pagamenti di ordini e wallet già addebitati possono essere restituiti al wallet del cliente come credito del negozio, e i crediti errati possono essere annullati.
- **Gestione Wallet del Personale** — Il personale autorizzato ai pagamenti può cercare i wallet dei clienti, visualizzare i registri, applicare correzioni manuali del saldo e congelare i wallet per bloccare tutte le attività.
- **Wallet di Credito del Negozio** — Ogni cliente dispone di un saldo di credito del negozio per valuta, che può visualizzare e spendere, con una cronologia completa delle proprie transazioni.
- **Ciclo di Vita delle Transazioni** — Saldare, riconciliare, rimborsare, annullare, revocare e registrare i fallimenti per i pagamenti con una traccia di audit completa degli addebiti.
- **Registro Wallet e Riconciliazione** — Ogni modifica al wallet viene registrata in un registro in sola appendice, riconciliato con i saldi memorizzati per rilevare e segnalare eventuali discrepanze.
- **Verifica Webhook** — Ricevere eventi del provider con verifica della firma crittografica, deduplicazione idempotente e retry degli eventi falliti.

## Ordini e resi

- **Ordini Multi-Valuta** — Ogni ordine memorizza gli equivalenti in valuta base dei suoi campi monetari a un tasso di cambio bloccato accanto alla valuta del cliente.
- **Ciclo di Vita e Gestione Ordini** — Il personale effettua, modifica, cambia stato, annulla e imposta lo stato di pagamento degli ordini durante il loro intero ciclo di vita, con annullamenti non pagati invertiti automaticamente.
- **Scorte e Adempimento Ordini** — Le scorte sono riservate per gli ordini aperti, dedotte alla spedizione e rilasciate o ri-riservate man mano che gli ordini vengono annullati, rimborsati o riaperti.
- **Tracciamento Vendite Prodotti** — Le quantità degli ordini pagati incrementano i conteggi di vendita per prodotto per la classifica dei bestseller, escludendo i componenti dei bundle e gli ordini di test.
- **Riordino Rapido** — I clienti ricostruiscono un carrello da un ordine passato, con ogni articolo ri-verificato per disponibilità attuale, scorte e stato di backorder.
- **Flusso di Rimborso** — I rimborsi totali o parziali vengono calcolati, allocati tra i pagamenti catturati, eseguiti, regolati con il provider o registrati quando pagati manualmente.
- **Resi e RMA** — I clienti richiedono il reso per ordini consegnati e il personale approva, rifiuta, ispeziona, rimborsa e traccia la spedizione di reso dall'inizio alla fine.
- **Indirizzi cliente con versioni** — I clienti salvano indirizzi di spedizione e fatturazione riutilizzabili con un indirizzo predefinito per tipo; le modifiche creano nuove versioni in modo che gli ordini precedenti mantengano l'indirizzo originale.

## Spedizione e smistamento

- **Account Corrieri e Tariffe in Tempo Reale** — Collega gli account dei corrieri per ottenere tariffe di spedizione in tempo reale e acquistare etichette prepagate, con test di connessione.
- **Ritiro in Negozio** — Offri il ritiro in sedi fisiche con fasce orarie prenotabili, vincolate dagli orari di apertura e dalla capacità giornaliera.
- **Consegna Locale** — Offri la consegna solo a indirizzi entro una distanza configurata da una sede di spedizione.
- **Evasione da Multi-Magazzino** — Spedisci dal magazzino corretto in base al paese di destinazione utilizzando una catena di fallback basata sulla priorità.
- **Tabelle Tariffarie** — Addebita prezzi di spedizione a scaglioni selezionati in base al peso, al sottototale o alla quantità del carrello.
- **Etichette di Reso** — Genera PDF con etichette di reso RMA per le richieste di reso.
- **Tracciamento Spedizioni** — Traccia le spedizioni tramite interrogazione dei corrieri e webhook, mantenendo sincronizzati lo stato dell'ordine e i numeri di tracciamento.
- **Documenti di Spedizione** — Genera note di imballaggio, fatture commerciali e moduli doganali CN22/CN23 per le spedizioni.
- **Promozioni di Spedizione** — Regola il costo di spedizione con spedizione gratuita, sconti, sostituzioni o sovrapprezzi applicati da regole ordinate per priorità.
- **Zone di Spedizione** — Definisci zone di spedizione geografiche per paese, stato e modello di codice postale, mantenendo sincronizzato il filtraggio dei metodi di pagamento al checkout.

## Punto vendita

- **Integrazione lettore di carte** — Accetta pagamenti con carta tramite un lettore integrato, inclusa l'autorizzazione e l'annullamento.
- **Integrazione lettore di carte** — I lettori di carte Stripe si accoppiano a un terminale, mostrano uno splash screen con branding e segnalano lo stato della connessione testata.
- **Checkout e vendite** — Gli addetti consultano il catalogo, scansionano i codici a barre, creano un carrello, associano un cliente e completano una vendita pagata.
- **Display per il cliente** — Accoppia uno schermo secondario rivolto al cliente a un terminale utilizzando codici di accoppiamento monouso.
- **Display per il cliente** — Uno schermo secondario si accoppia a un terminale con un codice a 6 cifre a breve scadenza per mostrare ai clienti la transazione e le promozioni.
- **Ricevute digitali** — I clienti ricevono una ricevuta POS via email, SMS o WhatsApp e possono visualizzarla a un URL pubblico senza account.
- **Report vendite di fine giornata** — Genera i totali delle vendite giornaliere di un terminale con ripartizione per metodo di pagamento e prodotti principali per ricavi.
- **Inventario e controllo scorte in negozio** — Visualizza i livelli di scorte e la cronologia dei movimenti per magazzino e registra aggiustamenti per ricezione, danneggiamento, riconteggio e reso.
- **Modalità offline** — Mette in cache catalogo, clienti e ordini per l'uso offline e riproduce le vendite offline in coda una volta ricollegato, deduplicati per ID locale.
- **Carrelli in pausa** — Mette in pausa un carrello in fase di transazione e lo ripristina in seguito per servire più clienti contemporaneamente.
- **Carrelli in pausa** — Gli addetti salvano un carrello in corso per servire un altro cliente e lo ripristinano in seguito, con i carrelli in pausa obsoleti che scadono automaticamente.
- **Ricevute e ricerca ordini** — Cerca ordini POS, stampa ricevute termiche e invia ricevute digitali via email, SMS o WhatsApp.
- **Rimborsi e annullamenti** — Elabora rimborsi totali o parziali al metodo originale o alla carta regalo e annulla vendite in contanti della sessione corrente restituendo le scorte.
- **Gestione turni e contanti** — Apri e chiudi i turni degli addetti con movimenti di contanti in entrata/uscita e riconciliazione tra cassetta prevista e effettiva.
- **Gestione turni e riconciliazione contanti** — Gli addetti aprono e chiudono i turni con un fondo cassa iniziale, registrano contanti in entrata/uscita e riconciliano i contanti contati rispetto a quelli previsti alla chiusura.
- **Pagamenti misti** — Una singola vendita può essere pagata con contanti, carta, carta regalo o più metodi di pagamento.
- **Controlli sconti staff** — Lo staff applica voucher e sconti manuali entro limiti impostati, con override tramite PIN del manager per importi oltre i limiti.
- **Controlli sconti staff** — Gli sconti manuali vengono verificati rispetto ai limiti per addetto e richiedono un PIN del manager quando li superano.
- **Accesso staff e sblocco terminale** — Lo staff si autentica e sblocca un terminale tramite PIN, tessera ID o biometria WebAuthn, con escalation al manager dopo ripetuti fallimenti.
- **Blocco terminale e sblocco staff** — I terminali bloccati vengono sbloccati tramite PIN, tessera o biometria, con blocco dopo ripetuti fallimenti e una traccia di audit completa degli eventi di blocco.
- **Gestione terminali** — Accoppia un dispositivo POS a un terminale tramite codice di accoppiamento, carica il suo magazzino e configurazione e traccia i heartbeat.

## Abbonamenti e ricorrenti

- **Cancellazione e Riattivazione** — Cancella gli abbonamenti immediatamente o alla fine del periodo, scadili quando il periodo termina e riattiva quelli cancellati entro la finestra consentita.
- **Solleciti e Recupero Pagamenti** — Riprova i pagamenti falliti con backoff, recupera i pagamenti durante un periodo di grazia, cancella gli abbonamenti irrecuperabili e invia email ai clienti su prove, rinnovi e carte in scadenza.
- **Periodi di Prova Gratuiti** — Avvia gli abbonamenti con un periodo di prova che si converte automaticamente in fatturazione a pagamento alla fine della prova.
- **Pausa e Ripresa** — Metti in pausa un abbonamento attivo o in prova con una data di ripresa automatica opzionale, e riprendilo manualmente o automaticamente.
- **Upgrade e Downgrade Piano** — I clienti cambiano piano con addebiti o crediti proporzionali applicati immediatamente, e le modifiche pianificate in sospeso possono essere annullate prima che abbiano effetto.
- **Fatturazione Ricorrente** — Calcola automaticamente il prezzo e addebita ogni ciclo di abbonamento, applicando extra e sconti, e genera un ordine pagato per ogni rinnovo saldato.
- **Metodi di Pagamento Salvati** — Acquisisce e memorizza un token di pagamento riutilizzabile fuori sessione per ogni cliente, consentendone l'aggiornamento o la rimozione quando non in uso.

## Analisi clienti

- **Recupero Carrello Abbandonato** — I carrelli abbandonati vengono acquisiti, le email di recupero vengono messe in coda per gli acquirenti selezionati e i carrelli recuperati vengono marcati.
- **Analisi delle Coorti** — I commercianti raggruppano i clienti per mese di primo acquisto, canale e categoria e monitorano la ritenzione e il fatturato nel tempo.
- **Preferenze di Comunicazione e Opt-Out** — I clienti controllano quali email o SMS di marketing e app ricevono, con messaggi transazionali protetti e disiscrizione da tutto con un clic, e ogni invio è regolato da queste scelte.
- **Dashboard Account Cliente** — Gli acquirenti vedono la propria cronologia ordini, tendenze di spesa, segmento, stato fedeltà e metriche dell'account in un unico posto.
- **Account Clienti e Checkout Ospite** — Gli acquirenti acquistano come ospiti o clienti registrati, e i record degli ospiti vengono convertiti in account completi e i duplicati consolidati per email.
- **Note Cliente** — Il personale registra note testuali su un cliente con date di follow-up opzionali e tracciamento dell'autore.
- **Tracciamento Risparmi Cliente** — Gli acquirenti vedono quanto hanno risparmiato da buoni, fedeltà e vendite, oltre ai risparmi che potrebbero ancora realizzare.
- **Segmentazione Clienti** — I clienti vengono classificati automaticamente in segmenti, con insight su fatturato e rischio per segmento e un'export CSV per il personale.
- **Valore a Vita e Previsione di Churn** — I commercianti vedono il valore a vita storico e previsto di ogni cliente con un livello di confidenza e un punteggio di rischio di churn.
- **Insight su Opt-In e Coinvolgimento** — I commercianti vedono totali e tassi di opt-in, report di verifica e tendenze, oltre a una frequenza di contatto consigliata per cliente basata sulla cronologia di ordini e coinvolgimento.
- **Verifica Opt-In** — L'email di marketing utilizza la doppia conferma opt-in e i numeri SMS vengono verificati con un codice a tempo limitato prima che siano consentiti messaggi promozionali.
- **Raccomandazioni di Prodotti Personalizzate** — Gli acquirenti ricevono suggerimenti di prodotti basati sulla loro cronologia di acquisti, categorie preferite, lista dei desideri e vendite correnti.
- **Privacy e Conformità GDPR** — I commercianti possono anonimizzare irreversibilmente un cliente, esportare i dati di preferenze e consenso di un cliente e mantenere una traccia di audit immutabile con conservazione automatica dei log.

## Marketing e crescita

- **Badge di Raggiungimento** — I membri ottengono automaticamente badge per comportamenti come numero di ordini, spesa, recensioni e serie consecutive, con eventuali ricompense in punti.
- **Pagamenti Affiliazione** — Le commissioni approvate superiori a una soglia minima vengono raggruppate in pagamenti che gli affiliati possono richiedere e il personale elabora tramite PayPal o Airwallex, con tracciamento completo dello stato.
- **Pagamenti Affiliazione** — Pagare le commissioni di affiliazione tramite provider collegati singolarmente o in batch nativi, con stime di commissioni e arrivo e annullamento dei pagamenti in corso.
- **Programmi di Affiliazione** — Crea e gestisci più programmi di affiliazione con commissioni percentuali o fisse, passando ciascuno tra gli stati attivo, in pausa e archiviato.
- **Iscrizione e Approvazione Affiliati** — Gli affiliati si registrano e fanno domanda ai programmi, e il personale li approva, rifiuta, sospende o riattiva con notifiche automatiche.
- **Revisione e Approvazione dell'Attribuzione** — Le attribuzioni di referral in attesa vengono validate rispetto alle regole di idoneità e approvate, rifiutate o scadute automaticamente prima del rilascio delle ricompense.
- **Sincronizzazione feed automatizzata** — Rigenera e distribuisce i feed con pianificazione oraria, giornaliera o settimanale, invia aggiornamenti ai provider che lo supportano ed elimina i file feed in cache obsoleti.
- **Compilazione SEO Automatica e in Blocco** — Compila automaticamente i meta titoli e le descrizioni mancanti al salvataggio o in blocco per i tipi di contenuto selezionati, senza sovrascrivere i valori esistenti.
- **Iscrizione Automatica** — I nuovi clienti vengono iscritti come membri fedeltà al momento della registrazione e ricevono il bonus di iscrizione configurato.
- **Importazione ed Esportazione Massiva di Buoni** — I commercianti importano, validano, anteppiano ed esportano grandi set di buoni come CSV o XLSX, con colonne sicure per il round-trip e gestione di salti, sovrascritture o errori.
- **Gestione Commissioni** — Le commissioni vengono calcolate sugli ordini idonei, approvate o rifiutate dal personale e annullate automaticamente in caso di rimborso o cancellazione, con email inviata all'affiliato a ogni passaggio.
- **Ricompense Bilaterali** — Le ricompense per chi riferisce e chi viene riferito (credito store, coupon o vantaggi) vengono create, emesse, riscattate e scadute, con email di stato e annullamento automatico per ordini cancellati o rimborsati.
- **Account provider feed** — Collega più account feed di marketplace per negozio con credenziali testate e crittografate, un account primario designato e controlli per abilitare/disabilitare o eliminare.
- **Carte Regalo** — Le carte regalo basate su buoni legacy riportano il saldo rimanente e originale e vengono addebitate sugli acquisti fino all'esaurimento.
- **Provider feed installabili** — Installa e aggiorna i componenti dei provider di feed di marketplace dal server di aggiornamento Spwig.
- **Campagne di Fedeltà** — Campagne di fedeltà multistep attivate da eventi eseguono azioni mirate per segmento e livello, con tempi di raffreddamento, ramificazioni dei passaggi e gruppi di controllo A/B.
- **Punti Fedeltà** — I membri guadagnano, detengono e perdono punti su un registro immutabile che copre guadagni da ordini e azioni, bonus, aggiustamenti amministrativi, scadenza, rilascio in sospeso e annullamenti.
- **Livelli di Fedeltà** — I membri vengono promossi o retrocessi automaticamente tra i livelli in base alla loro spesa, al numero di ordini e ai punti vitalizi.
- **Generazione feed marketplace** — Converte il catalogo pubblicato in feed di prodotto standardizzati in XML, CSV o JSON per Google Shopping, Facebook e altri marketplace, con anteprima e download.
- **Segmenti di Membri** — I membri vengono raggruppati in segmenti dinamici basati su regole da criteri di livello, punti, ordini, spesa, recenza e riscatto per il targeting.
- **Report Mensili Affiliazione** — Ogni affiliato attivo riceve un report mensile programmato delle sue commissioni del mese precedente, dei principali ordini e del saldo in sospeso.
- **Account Provider di Pagamento** — Collegare, testare e gestire uno o più account dei provider di pagamento con credenziali crittografate e un account predefinito per tipo di provider.
- **Installazione e Aggiornamenti Provider di Pagamento** — Installare i pacchetti dei provider di pagamento dal server dei componenti e mantenerli aggiornati alla loro ultima versione.
- **Tracciamento Stato Pagamenti** — Mantenere aggiornati i record dei pagamenti tramite webhook del provider verificati con firma e sincronizzazione periodica dello stato.
- **Dashboard Prestazioni Programma** — Le metriche della dashboard con limiti di data coprono il funnel di referral, i tassi di conversione, il carico di lavoro in sospeso, il rischio, i valori delle ricompense e i principali referenti, con la rimozione degli eventi a basso valore su un piano di conservazione.
- **Limiti di Riscatto e Tracciamento Utilizzo** — I buoni applicano limiti di utilizzo totali e per cliente in modo atomico al momento dell'ordine e rilasciano il loro utilizzo quando un ordine non pagato viene annullato.
- **Rilevamento Frodi Referral** — Ogni referral viene valutato per il rischio da IP condivisi, dispositivi, velocità e controlli di idoneità, e i casi ad alto rischio vengono riesaminati e rifiutati automaticamente.
- **Tracciamento Funnel di Referral** — I clic, le registrazioni e i primi ordini da ciascun link di referral vengono registrati e aggregati in conteggi per singolo referente.
- **Link e Inviti di Referral** — Ogni cliente ottiene un link di referral unico che può condividere come URL, codice QR o email di invito personalizzata.
- **Ricompense e Riscatto** — I membri spendono punti per ricompense e sconti, con il ciclo di vita completo del riscatto gestito: riscatta, conferma, esegui, annulla, scade e rimborsa.
- **Generatore di Contenuti SEO** — Genera meta titoli, meta descrizioni e parole chiave per un prodotto, una categoria o altro oggetto di contenuto a partire dai suoi campi esistenti.
- **Dashboard di Copertura SEO** — Mostra la completezza SEO di tutto il sito, le bandelle di stato per elemento e gli oggetti che mancano ancora di metadati, con link per modificarli.
- **Configurazione Provider SEO** — Collega, testa, installa e aggiorna i provider di generazione SEO con credenziali crittografate, con fallback a un provider integrato.
- **Premi per la condivisione e storico membri** — I membri fedeltà guadagnano badge per la condivisione sociale e possono visualizzare i propri totali di condivisione, la ripartizione per piattaforma e lo storico recente delle condivisioni.
- **Tracciamento e conteggio condivisioni** — Ogni condivisione da parte di ospiti e clienti registrati viene registrata e aggregata in conteggi pubblici per piattaforma e totali, visualizzati sui contenuti.
- **Pulsanti di condivisione social** — Gli acquirenti trovano pulsanti di condivisione su prodotti, categorie, post del blog e pagine, con il merchant che controlla piattaforme, posizionamento e aspetto.
- **Analisi della condivisione social** — Lo staff visualizza i totali delle condivisioni, le tendenze, le ripartizioni per piattaforma, i contenuti e i condivisori principali, con report filtrabili su eventi e conteggi di condivisione.
- **Link di Tracciamento e Attribuzione** — Gli affiliati generano link di tracciamento unici e i clic vengono registrati con un cookie specifico del programma per attribuire gli ordini completati all'affiliato che li ha riferiti.
- **Applicazione Buoni al Checkout** — Gli acquirenti applicano e rimuovono codici sconto dal carrello, con lo sconto validato e registrato sull'ordine.
- **Attribuzione Campagne Buoni** — Quando un buono riscattato è legato a una campagna, l'ordine accredita quella campagna come punto di contatto per le entrate.
- **Restrizioni ed Eleggibilità Buoni** — I commercianti controllano chi può riscattare un codice e quando, utilizzando finestre di validità e regole avanzate come gruppo utenti, dominio email, paese, metodo di pagamento e giorno/ora.
- **Buoni e Coupon** — I commercianti creano codici sconto percentuali, a valore fisso o carte regalo, con regole di sconto per codice e una singola valuta emessa.

## Email e comunicazioni

- **Traduzione Modelli Email con AI** — Traduce i modelli email nelle lingue di destinazione utilizzando attività di traduzione AI che scrivono i risultati direttamente nel modello.
- **Tracciamento Consegna e Interazione** — Traccia aperture, clic, rimbalzi e reclami tramite pixel di tracciamento, reindirizzamenti dei clic, tagging dei link UTM e webhook verificati del provider.
- **Stato di Consegna e Test Sandbox** — Registra lo stato di consegna dei messaggi inviati e instrada i destinatari non in whitelist verso un percorso registrato ma non inviante in modalità sandbox.
- **DNS e Autenticazione Email** — Ottieni i record SPF/DMARC consigliati, valida MX/SPF/DKIM/DMARC tra i resolver e firma le email in uscita con DKIM per una consegna autenticata.
- **Coda e Consegna Email** — Mette in coda, invia, riprova, rilascia quelle trattenute e programma le email in uscita, con recupero dei messaggi bloccati e limitazione dell'invio marketing.
- **Modifica e Versionamento Modelli Email** — Personalizza, clona e versiona i modelli email transazionali e di marketing, con output MJML renderizzato e possibilità di ripristinare versioni precedenti.
- **Disiscrizione e Privacy dei Messaggi** — Salta l'invio ai clienti che hanno disabilitato quel tipo di messaggio e oscura i codici di accesso/verifica quando si visualizzano i messaggi inviati.
- **Account di Invio e Routing** — Instrada le email all'account di invio corretto in base allo scopo transazionale o di marketing, testa la connettività dell'account e impedisce la rimozione dell'ultimo mittente transazionale.
- **Messaggistica SMS e WhatsApp** — Invia SMS transazionali e messaggi WhatsApp con template pre-approvati ai clienti, con sostituzione di variabili e un account predefinito per canale.
- **Configurazione e Gestione Provider SMS** — Installa i componenti dei provider SMS/WhatsApp, archivia le credenziali crittografate, testa la connessione e mantiene i provider aggiornati.

## Blog & Contenuti

- **Link degli annunci** — Collega un annuncio a un prodotto, una categoria, un post del blog, una pagina o un URL personalizzato come destinazione cliccabile.
- **Pop-up degli annunci** — Apri un annuncio selezionato come modale con immagine di banner o di sfondo, testo del corpo e un link di invito all'azione.
- **Scoperta e ricerca nel blog** — I lettori possono sfogliare, paginare, cercare per testo e filtrare gli articoli pubblicati per categoria, tag e selezione in evidenza.
- **Abbonati via email** — I lettori si abbonano con doppia conferma e ricevono email immediate, settimanali o mensili sui nuovi articoli filtrati per categoria, con gestione autonoma delle preferenze e della disiscrizione.
- **Creazione e pubblicazione articoli** — Il personale può creare, modificare, eliminare definitivamente, pubblicare e riportare in bozza gli articoli, mentre i lettori pubblici vedono solo i contenuti pubblicati.
- **Metriche di coinvolgimento lettori** — Ogni articolo registra un conteggio delle visualizzazioni deduplicato per sessione e mostra un tempo di lettura stimato.
- **Feed RSS** — Un feed RSS configurabile pubblica gli articoli recenti come contenuto completo o estratti, con metadati di autore e tassonomia.
- **Annunci programmati** — Imposta una data di scadenza facoltativa affinché un annuncio smetta di essere visualizzato automaticamente una volta superata.
- **Pubblicazione programmata** — A un articolo può essere assegnato un orario di pubblicazione futuro validato e viene pubblicato automaticamente alla scadenza.
- **Condivisione automatica sui social** — Gli account social collegati pubblicano automaticamente ogni nuovo articolo con link contrassegnati per la campagna, e le condivisioni vengono aggiornate con token e ritentate in caso di errore.
- **Barra annunci del negozio** — Mostra gli annunci attivi nell'area di notifica dell'intestazione del negozio, con rotazione e chiusura da parte dell'acquirente che persiste per la sessione.
- **Annunci tradotti** — Visualizza titolo, corpo e testo del link di un annuncio nella lingua del visitatore quando è disponibile una traduzione.

## Progettazione & Negozio

- **Personalizzazione del marchio** — Cambia colori, caratteri, spaziatura e altri token di progettazione senza bisogno di codice e vedili compilati nel foglio di stile del negozio in tempo reale con un anteprima.
- **Logica Condizionale** — Le regole modificano l'obbligatorietà, la visibilità, i valori forzati e il salto di passaggio in base a ciò che inserisce il visitatore.
- **Modalità scura** — I temi possono dichiarare token in modalità scura e ottenere CSS corrispondente generato per l'impostazione prefers-color-scheme.
- **Cascata dei token di progettazione** — Sovrascrivi i valori della progettazione a livello di marchio, tema e componente con un ordine di priorità definito, modificabile dal costruttore del marchio o dal lato tema.
- **Costruttore di Moduli Drag-and-Drop** — Il personale crea e riordina moduli con campi tipizzati, sezioni multipasso e duplicazione con un clic, per poi renderizzarli nel negozio online.
- **Costruttore di intestazione e piè di pagina** — Assembla le aree di intestazione e piè di pagina da layout e widget preimpostati, con un'anteprima in tempo reale di ciascun widget prima della pubblicazione.
- **Menu di navigazione** — Costruisci la navigazione di intestazione e piè di pagina che mostra o nasconde gli elementi in base al visitatore, in base alle regole di visibilità del dispositivo e della sessione.
- **Livelli di sicurezza della pagina** — Controlla quali componenti e personalizzazioni sono consentiti su una pagina validando i permessi di tipo componente, livello e posizione.
- **Modelli di pagina e componenti** — Visualizza le pagine da modelli di componente registrati e versionati, con contesto dell'istanza e della pagina uniti per la visualizzazione.
- **Gestione ed Esportazione Risposte** — Il personale esporta le risposte completate in CSV e recupera o elimina definitivamente i moduli eliminati dal cestino.
- **Protezione dallo Spam** — I controlli Honeypot e reCAPTCHA scartano o rifiutano silenziosamente i messaggi spam prima che vengano salvati.
- **Azioni e Notifiche di Invio** — Ogni invio può attivare email di notifica al personale, risposte automatiche con template e webhook firmati verso sistemi esterni.
- **Acquisizione e Validazione Invii** — I visitatori inviano moduli con campi validati lato server, upload di file sicuri e bozze salvate per il completamento parziale.
- **Toolkit per sviluppatori di temi** — Gli sviluppatori ottengono un ambiente di lavoro tokenizzato che sincronizza i file del tema da un SDK o ZIP, compila CSS token e verifica il tema prima del rilascio.
- **Sistema del tema** — Sfoglia, installa e mantieni aggiornati i temi del negozio dal catalogo del server di aggiornamento, con preset di intestazione/piè di pagina inclusi nell'installazione.
- **Tipi di widget** — Posiziona e visualizza in anteprima widget del negozio come logo, ricerca, carrello ridotto, menu account e selettori di lingua/euro.

## Costruttore di Pagine

- **Costruttore di elementi personalizzati** — Componi elementi di pagina riusabili da elementi base in un editor ad albero, utilizzando gli schemi di layout a colonne per disporre i contenitori figli.
- **Bozza, Pubblicazione e Cronologia delle versioni** — Modifica in bozza, pubblica una singola versione live, visualizza anteprime salvate e ripristina la pagina in una versione precedente.
- **Collegamento dati in tempo reale** — Mappa i campi del contenuto dell'elemento ai campi di un modello, in modo che gli elementi visualizzino dati record reali, inclusi valori calcolati, anteprime multimediali, prezzi e date.
- **Anteprima in tempo reale con record reali** — Anteprima e visualizza un elemento personalizzato rispetto a un record reale selezionato prima della sua pubblicazione nel negozio.
- **Pagine multilingua** — Traduci il contenuto di pagine e elementi in più lingue, immediatamente o tramite compiti in background pianificati, ricorrendo alla lingua base quando non esiste una traduzione esatta.
- **Modelli di pagina e elemento** — Inizia una pagina da un modello memorizzato e riutilizza pagine o elementi esistenti clonandone l'intera struttura.
- **Impostazioni e SEO per pagina** — Imposta SEO, tema, intestazione/piè di pagina, progettazione, autenticazione, cache e opzioni di traduzione di una pagina, oltre a un'anteprima catturata.
- **Libreria di elementi riusabili** — Salva, sfoglia, cerca e filtra una libreria di elementi personalizzati per nome, modello obiettivo e stato attivo.
- **Regole di visibilità e targeting** — Mostra o nascondi elementi in base al visitatore utilizzando regole geo, lingua, valuta, orario e programma, con contenuti per visitatore visualizzati solo quando la catena di regole viene superata.
- **Editor visivo della pagina** — Costruisci e organizza le pagine da elementi nidificati, quindi salva, riordina, duplica o elimina i loro, mantenendo sincronizzata la bozza della pagina.

## Libreria Media

- **Libreria multimediale** — Carica, organizza in cartelle, tagga, modifica in blocco e traccia dove ogni immagine o video viene utilizzato nel negozio.
- **Traduzione multimediale** — I campi di testo delle risorse, come testo alternativo e didascalie, possono essere tradotti in più lingue e contrassegnati come verificati.
- **Cestino e recupero risorse** — Le risorse eliminate vanno in un cestino dove possono essere ripristinate o eliminate definitivamente, in modo che nulla venga perso per errore.
- **Ottimizzazione immagini responsive** — Le immagini vengono convertite in AVIF/WebP con più dimensioni di miniature e servite come sorgenti picture responsive dimensionate per ciascun dispositivo.
- **Hosting e streaming video** — I video caricati vengono trascodificati in WebM/MP4, serviti con supporto alla ricerca e un fotogramma poster per le pagine di prodotto e contenuti.

## Cerca e Scopri

- **Ricerca nei Documenti** — Indicizza e cerca il testo all'interno di file PDF, Word, Excel e testo semplice caricati.
- **Analisi della Ricerca** — Visualizza le query in tendenza e senza risultati, i tassi di clic e le statistiche della dashboard, con esportazione in CSV.
- **Autocompletamento della Ricerca** — Mostra corrispondenze predittive mentre l'acquirente digita, raggruppate per prodotti, categorie, marchi e post del blog.
- **Reindirizzamenti della Ricerca** — Reindirizza termini di ricerca specifici a un URL scelto utilizzando regole esatte, contenute, prefisso o regex.
- **Ricerca nel Sito** — I clienti cercano prodotti, categorie, marchi e post del blog con filtri per tipo, prezzo e disponibilità, ordinamento, paginazione e risultati localizzati.
- **Tolleranza agli Errori di Battitura e Sinonimi** — Le query con errori di battitura o quasi corrispondenti restituiscono comunque risultati tramite correzione ortografica, corrispondenza approssimativa ed espansione dei sinonimi.

## Internazionalizzazione

- **Traduzione dei Contenuti con IA** — Traduce i contenuti di prodotti, pagine e email nelle lingue attive utilizzando l'IA, su richiesta o in blocco, con una vista di copertura che mostra ciò che resta da tradurre.
- **Provider di Tassi di Cambio** — Collega provider esterni di tassi, testa le loro credenziali, sceglie uno primario e sincronizza automaticamente i tassi con una catena di fallback prioritaria.
- **Regole aziendali Geo** — Esegue regole definite dal merchant che impostano la valuta, mostrano un banner o reindirizzano in base al paese, alla regione, al tipo di dispositivo o allo stato VPN del visitatore.
- **Rilevamento GeoIP** — Rileva il paese, la regione e la città di un visitatore dal suo IP e imposta automaticamente la sua valuta e lingua, con configurazione del provider, test in tempo reale, correzione dell'accuratezza e override manuale del visitatore.
- **Tassi di Cambio Bloccati per Ordine** — Registra il tasso esatto, la coppia di valute e la fonte utilizzata al momento dell'ordine per una traccia storica verificabile.
- **Sovrascritture Manuali dei Tassi** — Imposta tassi fissi propri per ogni coppia di valute che hanno la precedenza sui provider e bloccali in modo che la sincronizzazione automatica non li sovrascriva.
- **Conversione Multi-Valuta** — Converte importi tra valute con un markup configurabile e arrotondamento per valuta di destinazione, risolvendo tramite tassi da cache, manuali e provider.
- **Lingue del Negozio Online** — Attiva o disattiva le lingue del negozio online e imposta quella predefinita; l'attivazione di una lingua mette automaticamente in coda la traduzione delle stringhe dell'interfaccia.
- **Traduzione delle Stringhe dell'Interfaccia** — Traduce e sovrascrive ogni stringa dell'interfaccia del negozio per lingua, importa pacchetti di traduzione e blocca chiavi specifiche dalla traduzione automatica.
- **Editor di Traduzione e Blocco Campi** — Modifica i valori dei campi sorgente e tradotti per lingua e blocca singoli campi in modo che la traduzione automatica non sovrascriva la formulazione manuale.
- **Provider di Traduzione** — Collega account di provider esterni di traduzione automatica con credenziali archiviate e testa la connessione prima dell'uso.
- **Analisi visitatori e traffico** — Registra le visualizzazioni di pagina e riporta le tendenze del traffico, le pagine principali e di atterraggio, l'attribuzione delle campagne UTM e i referrer in un intervallo di date scelto, con conservazione automatica dei dati.

## Commercio Agente

- **Identità e Controlli di Spesa degli Agenti** — Ogni agente chiamante viene identificato e autenticato, con limiti di spesa per agente, metodi di pagamento consentiti e limiti di frequenza verificabili o bloccabili.
- **Catalogo e Scoperta per Agenti** — Gli agenti di shopping AI possono scoprire il tuo negozio e sfogliare, cercare e visualizzare i prodotti in un formato standard.
- **Checkout e Ordini Agentici** — Gli agenti AI possono creare un carrello, impostare indirizzo e spedizione, pagare e effettuare un ordine, con un registro firmato di ciò che è stato autorizzato.
- **Controlli e Prontezza per il Commercio Agente** — Attiva o disattiva il commercio degli agenti per protocollo, usa un interruttore di emergenza e visualizza un unico verdetto di prontezza per il negozio.
- **Chiavi di Firma del Merchant** — Il negozio gestisce le chiavi crittografiche che firmano le transazioni e i mandati degli agenti, con rotazione, dismissione e un set di chiavi pubbliche pubblicato.
- **Registro di Audit degli Agenti con Evidenza di Manomissione** — Ogni azione dell'agente viene scritta in un registro append-only a catena di hash che non può essere alterato o eliminato.

## Azienda e Sicurezza

- **Controllo Accesso Amministratore** — Decidi quale personale può accedere all'area admin, quali sezioni vede in base alla categoria di autorizzazione e se è limitato alla sola lettura.
- **Audit Copertura Autorizzazioni** — Segnala le aree gestite dall'admin non coperte da alcuna categoria di autorizzazione del ruolo, assicurando che nessuna parte del backend rimanga non governata.
- **Autorizzazioni Personale POS** — Controlla quale personale può utilizzare i terminali POS e unisce i limiti di autorizzazione effettivi tra i ruoli per la cassa al momento dell'accesso.
- **Accesso Single Sign-On (SSO)** — Il personale accede e si disconnette dall'area admin utilizzando il provider di identità OIDC esistente della tua azienda.
- **Sicurezza Connessione SSO** — I segreti client SSO sono cifrati a riposo e le connessioni al provider sono limitate a endpoint HTTPS validati per prevenire SSRF e DNS-rebinding.
- **Provisioning Personale e Mappatura Ruoli** — Gli account del personale vengono creati al primo accesso e concessi i diritti di staff o admin in base all'appartenenza al gruppo del provider di identità; gli accessi di non-personale sono bloccati.
- **Ruoli Personale e Gestione Team** — Crea ruoli da otto preset o tramite clonazione, assegna e rimuovi membri del personale, e le autorizzazioni di ciascun ruolo vengono applicate automaticamente.

## Piattaforma e Amministrazione

- **Token di accesso API per amministratori** — Crea, autentica e revoca token bearer per l'accesso all'API amministrativa con scadenza per token, elenco IP consentito e ambito di privilegi minimi.
- **Importazione avanzata tipi di prodotto** — Importa tipi di prodotto WooCommerce complessi — bundle, compositi, add-on, carte regalo, prenotazioni e abbonamenti — risolvendo i riferimenti incrociati tra prodotti dopo la prima passata.
- **Ritentativi automatici e stato endpoint** — Le consegne fallite vengono ritentate con backoff esponenziale, gli endpoint che falliscono ripetutamente vengono disabilitati automaticamente e puoi reimpostarli e riabilitarli da una vista di stato.
- **Marketplace di Componenti** — Sfoglia il catalogo del server di aggiornamento per temi, widget e componenti dei provider con ricerca e filtri, quindi installa qualsiasi elemento e visualizza la cronologia delle versioni.
- **Marketplace di Componenti** — I merchant possono sfogliare, filtrare e cercare temi, widget e componenti dei provider con tutti i dettagli prima dell'installazione.
- **Recensioni e Valutazioni dei Componenti** — I merchant leggono le valutazioni e le recensioni di altri negozi e inviano la propria valutazione e feedback sui componenti installati.
- **Aggiornamenti e Rollback dei Componenti** — Mantieni aggiornati i temi, i widget e i componenti dei provider installati con download verificati tramite checksum, controlli delle dipendenze, stato di salute post-installazione e rollback con un clic a una versione precedente.
- **Riscrittura contenuti e link** — Dopo l'importazione, scarica le immagini incorporate e trova i link del vecchio sito in modo che possano essere revisionati e ripuntati al nuovo negozio.
- **Gestione del consenso ai cookie** — Le scelte dei visitatori sui cookie nelle categorie necessari, analitici, di marketing e funzionali vengono registrate come registro di audit del consenso ai sensi dell'articolo 7(1) del GDPR.
- **Configurazione dominio personalizzato** — Punta il tuo dominio al negozio, con risoluzione DNS validata e server web configurato e ricaricato per servirlo.
- **Log di consegna e monitoraggio** — Sfoglia e ispeziona ogni tentativo di consegna con payload, stato, risposta e tempistica, visualizza le statistiche degli endpoint delle ultime 24 ore e fai sì che i vecchi record vengano eliminati automaticamente.
- **Segnalazione di errori e bug** — Gli errori di Python e del browser vengono catturati, deduplicati e raggruppati per l'invio al server di aggiornamento di Spwig, e il personale può inviare report dettagliati sui bug tramite una procedura guidata.
- **Hotfix e Patch** — Visualizza quali hotfix numerati della piattaforma mancano, applicali e, se necessario, esegui il rollback.
- **Rollback e recupero importazione** — Annulla, ritenta o annulla completamente un'importazione — fino ai singoli elementi falliti — e recupera i lavori lasciati in esecuzione da un worker non attivo.
- **Centro assistenza in-app** — Clienti e personale dispongono di una ricerca semantica sui temi di assistenza pubblicati, suggerimenti contestuali per pagina, classificazione per popolarità e un ciclo di feedback utile/non utile.
- **Pacchetti Linguistici** — Installa un pacchetto linguistico pronto che aggiunge file di localizzazione, sovrascritture delle stringhe UI, contenuti di aiuto e modelli di email tradotti per una nuova lingua del sito.
- **Licenza e Registrazione dell'Installazione** — Registra l'installazione con il server di aggiornamento e mantieni la sua licenza aggiornata tramite aggiornamenti verificati tramite firma.
- **Integrità di licenza e installazione** — L'accettazione della licenza software viene registrata ed è auditabile, le date di installazione sono verificate per l'integrità e le credenziali della piattaforma vengono mantenute aggiornate rispetto al server di licenza.
- **Feed di attività di vendita in tempo reale** — Le vendite, i rimborsi e gli eventi di registrazione degli sviluppatori vengono aggiunti a un feed di attività solo di append con dettagli su importo, valuta, prodotto e identità.
- **Domini personalizzati gestiti (hosting)** — Nei piani ospitati da Spwig, lo staff può aggiungere, verificare, ispezionare e rimuovere un dominio personalizzato tramite il server di controllo dell'hosting.
- **Installazione di Componenti con un Clic** — I merchant installano componenti gratuiti o con licenza direttamente nel loro negozio in una versione scelta.
- **Webhook in uscita** — Registra endpoint che ricevono eventi JSON quando cambiano ordini, prodotti, scorte, clienti, spedizioni, abbonamenti o pagamenti.
- **Componenti a Pagamento e Licenze** — I merchant acquistano componenti premium e le autorizzazioni della loro installazione vengono riconosciute per l'accesso all'installazione.
- **Aggiornamenti della Piattaforma** — Aggiorna la piattaforma del negozio a una nuova release su un canale scelto tramite un processo blue-green gestito, con avanzamento in tempo reale, note di rilascio, annullamento e rollback.
- **Consegna firmata e sicura** — Ogni evento è firmato con HMAC tramite un segreto per endpoint e consegnato solo a target HTTPS validati, in modo che i riceventi possano verificare l'autenticità e gli indirizzi interni vengano bloccati.
- **Migrazione e sincronizzazione Spwig** — Migra o sincronizza un intero negozio tra due istanze Spwig con anteprima delle differenze prima delle modifiche e trasferimento multimediale a lotti.
- **SSL e HTTPS** — Servi il negozio tramite HTTPS utilizzando un certificato gratuito Let's Encrypt, un certificato caricato da te, un certificato gestito esternamente o uno autofirmato.
- **Monitoraggio e rinnovo automatico SSL** — Scadenza, validità e stato di rinnovo dei certificati sono monitorati, e i certificati Let's Encrypt idonei vengono rinnovati automaticamente prima della scadenza.
- **Wizard di importazione negozio** — Importa catalogo, clienti e ordini da WooCommerce, Shopify, Magento o CSV con controlli preliminari, mapping dei campi e trasferimento delle immagini.
- **Test e modalità sandbox** — Invia un evento di test live per verificare che un endpoint sia raggiungibile ed esegui in modalità sandbox in cui le consegne esterne vengono registrate ma non inviate.
- **Cestino e ripristino** — I record eliminati vengono eliminati in modo soft e nascosti dalle viste normali invece di essere rimossi, e possono essere ripristinati intatti in seguito.
- **Autenticazione a due fattori e dispositivi fidati** — Gli accessi del personale sono protetti da un secondo fattore, con l'opzione di fidarsi di un browser o di un dispositivo mobile in modo che possa saltare la 2FA fino alla scadenza o alla revoca della fiducia.
