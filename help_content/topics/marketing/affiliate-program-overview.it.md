---
title: Panoramica del Programma di Affiliazione
---

La funzione di programma di affiliazione di Spwig ti consente di reclutare partner che promuovono i tuoi prodotti in cambio di commissioni. Questo canale di marketing amplia la tua portata attraverso influencer, blogger, creator di contenuti e ambasciatori del marchio che condividono link di tracciamento unici con il loro pubblico. Quando qualcuno clicca sul link di un affiliato ed effettua un acquisto, l'affiliato guadagna una commissione e tu acquisisci un cliente.

Questa panoramica spiega cos'è il programma di affiliazione, a chi è destinato e come i commercianti lo utilizzano per costruire una rete di partner che genera vendite.

![Dashboard del Commerciante](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Concetti Chiave

Comprendere questi termini fondamentali ti aiuterà a configurare e gestire il tuo programma di affiliazione:

| Termine | Definizione |
|------|------------|
| **Affiliato** | Un partner che promuove i tuoi prodotti e guadagna commissioni sulle vendite generate |
| **Programma** | Una struttura di commissioni con tassi, regole e impostazioni (puoi creare più programmi) |
| **Link di Tracciamento** | Un URL unico contenente il codice dell'affiliato (es. `yourstore.com/?ref=CODE`) |
| **Commissione** | Il pagamento che un affiliato guadagna per una vendita generata, calcolato in base alle regole del programma |
| **Durata del Cookie** | Per quanto tempo (in giorni) il cookie di tracciamento persiste dopo che un cliente ha cliccato su un link di affiliazione |
| **Pagamento** | Un pagamento in blocco che salda più commissioni approvate in una volta sola |
| **Dashboard del Commerciante** | La tua interfaccia di amministrazione per gestire programmi, affiliati, commissioni e pagamenti |
| **Portale Affiliati** | La dashboard pubblica in cui gli affiliati visualizzano i guadagni, ottengono i link di tracciamento e richiedono i pagamenti |

## Come Funziona

Il flusso di lavoro dell'affiliazione segue quattro fasi principali:

### 1. Candidatura
Gli affiliati scoprono il tuo programma e inviano candidature tramite il portale pubblico degli affiliati in `/affiliate/` sul tuo negozio. Puoi abilitare l'**approvazione automatica** per i programmi aperti o la **revisione manuale** per le partnership su invito.

### 2. Approvazione
Rivedi le candidature in sospeso in **Marketing > Affiliati**. Controlla il sito web, la presenza sui social media e l'adeguatezza del pubblico di ciascun candidato prima di approvare. Una volta approvati, gli affiliati ricevono le credenziali di accesso e possono accedere alla loro dashboard.

### 3. Promozione
Gli affiliati approvati ottengono link di riferimento unici dal loro portale. Condividono questi link in post di blog, social media, newsletter via email o ovunque si connettano con il loro pubblico. Spwig imposta un cookie di tracciamento quando qualcuno clicca sul link.

### 4. Guadagno
Quando un cliente effettua un ordine entro la durata del cookie, nel browser in cui ha cliccato il link, Spwig associa l'affiliato all'ordine. Se hanno cliccato sui link di diversi affiliati, vale l'ultimo. Spwig crea la commissione quando l'ordine viene consegnato. Le vendite allo sportello, i rinnovi degli abbonamenti e gli ordini che crei tu stesso non generano commissioni. Rivedi e approvi le commissioni in **Marketing > Commissioni**, quindi elabori i pagamenti quando gli affiliati raggiungono la soglia minima di pagamento.

## Panoramica del Flusso di Lavoro del Commerciante

In qualità di commerciante, gestisci l'intero ciclo di vita del programma dal tuo pannello di amministrazione:

### Creazione dei Programmi
Inizia creando uno o più programmi di affiliazione in **Marketing > Programmi di Affiliazione**. Ogni programma ha la propria struttura di commissioni, durata del cookie e impostazioni di approvazione. Potresti creare programmi separati per gli influencer (commissione più alta) rispetto ai partner generali (commissione più bassa).

### Revisione delle Candidature
Le nuove candidature degli affiliati appaiono in **Marketing > Affiliati** con lo stato **In Sospeso**. Rivedi ciascuna candidatura per verificare che il partner sia adatto al tuo marchio. Approva per attivare il loro account o rifiuta con una motivazione.

### Approvazione delle Commissioni
Quando gli affiliati generano vendite, le commissioni appaiono in **Marketing > Commissioni** con lo stato **In Sospeso**. Rivedi l'ordine collegato per verificare che sia legittimo (non un auto-riferimento, non un ordine restituito), quindi approvare o rifiutare di conseguenza.

### Elaborazione dei pagamenti
Una volta che gli affiliati accumulano commissioni approvate superiori alla soglia minima di pagamento, elabora i pagamenti in blocco in **Marketing > Payouts**. Spwig si integra con PayPal e Airwallex per i pagamenti automatizzati, oppure puoi registrare bonifici bancari manuali.

## Panoramica del flusso di lavoro degli affiliati

Comprendere come gli affiliati vivono il tuo programma ti aiuta a progettare un onboarding e un supporto migliori:

### Candidatura
Gli affiliati visitano il tuo portale affiliati, leggono i dettagli del programma (tasso di commissione, durata del cookie, termini di pagamento) e inviano una candidatura con i loro dati di contatto e i canali promozionali.

### Creazione dei link
Dopo l'approvazione, gli affiliati accedono alla loro dashboard per generare link di tracciamento. Possono creare link generici per lo store o link a prodotti/categorie specifici che desiderano promuovere.

### Promozione
Gli affiliati condividono i loro link di tracciamento ovunque si colleghino con potenziali clienti — post di blog, video YouTube, storie Instagram, newsletter email o siti di confronto.

### Richiesta di pagamenti
Gli affiliati monitorano i loro guadagni in tempo reale tramite la dashboard del portale affiliati. Quando il loro saldo approvato raggiunge la soglia minima di pagamento, possono richiedere un pagamento.

## Dove trovare ogni funzione

| Funzione | Posizione Admin | Descrizione |
|---------|---------------|-------------|
| **Programmi** | Marketing > Affiliate Programs | Crea e configura le strutture di commissione |
| **Affiliati** | Marketing > Affiliates | Rivedi le candidature, gestisci gli account affiliati |
| **Commissioni** | Marketing > Commissions | Rivedi e approva le commissioni in sospeso |
| **Payouts** | Marketing > Payouts | Elabori i pagamenti in blocco agli affiliati |
| **Impostazioni** | Marketing > Affiliate Settings | Impostazioni globali, provider di pagamento, personalizzazione del portale |
| **Dashboard** | Marketing > Affiliate Dashboard | Panoramica analitica con clic, ordini e totali delle commissioni |

Il portale rivolto agli affiliati è automaticamente disponibile in `/affiliate/` sull'URL pubblico del tuo store.

## Casi d'uso comuni

Ecco quattro modi comprovati con cui i commercianti utilizzano il programma affiliati Spwig per far crescere la propria attività:

### Partnership con influencer
Collabora con influencer social media che hanno un pubblico coinvolto nella tua nicchia. Offri tassi di commissione più elevati (15–20%) per attrarre influencer di qualità in grado di generare traffico significativo. Utilizza i link di tracciamento per misurare il ROI di ogni partnership.

### Ambasciatori del brand
Crea una rete di clienti fedeli che diventano sostenitori del brand. Offri a questi clienti ricorrenti account affiliati in modo che possano guadagnare commissioni quando raccomandano amici e familiari. Questo funziona particolarmente bene per prodotti di nicchia con comunità appassionate.

### Creatori di contenuti
Recluta blogger, YouTuber e podcaster che creano guide all'acquisto, recensioni o contenuti di confronto. Gli affiliati con contenuti evergreen possono generare referral costosi mese dopo mese.

### Reti di referral
Consenti ai clienti esistenti di unirsi al tuo programma e guadagnare commissioni condividendo i prodotti che amano. Questo crea un loop virale in cui i clienti soddisfatti diventano promotori, portando nuovi clienti che potrebbero a loro volta diventare affiliati.

## Suggerimenti

- **Inizia con un programma** — Crea un programma di partnership generale con un tasso di commissione del 10% e una durata del cookie di 30 giorni.

Puoi aggiungere programmi specializzati in seguito, una volta capito quali partner performano meglio.
- **Definisci aspettative chiare** — Documenta il tuo processo di approvazione, le tempistiche delle commissioni e la pianificazione dei pagamenti nel portale affiliati.

La trasparenza costruisce fiducia e riduce le richieste di supporto.
- **Monitora le frodi** — Rivedi attentamente le commissioni alla ricerca di segnali di allarme come auto-riferimenti (affiliati che acquistano dai propri link), tassi di reso insolitamente elevati o modelli di clic sospetti.

Rifiuta immediatamente le commissioni fraudolente.
- **Comunica regolarmente** — Invia aggiornamenti mensili ai tuoi affiliati con le novità del programma, evidenze del calendario promozionale e riconoscimenti per i migliori performer.


Una comunicazione attiva mantiene gli affiliati coinvolti e attivi nella promozione.
- **Ottimizza per mobile** — La maggior parte degli affiliati condivide i link sui social media, dove la maggior parte dei clic proviene da dispositivi mobili.

Testa il flusso di checkout su smartphone per garantire un'esperienza fluida ai clienti referenziati.
- **Fornisci asset creativi** — Rendi facile per gli affiliati promuovere i tuoi prodotti fornendo immagini banner, foto dei prodotti e testi precompilati che possono utilizzare nei loro contenuti.