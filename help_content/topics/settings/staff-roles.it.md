---
title: Ruoli del personale e autorizzazioni
---

I ruoli del personale ti consentono di controllare esattamente cosa ogni membro del team può vedere e fare — sia nel pannello di amministrazione che nel terminale POS. Definisci ruoli con autorizzazioni specifiche, quindi assegnali ai membri del personale. Un utente può avere più ruoli e le sue autorizzazioni effettive sono la combinazione di tutti i ruoli assegnati.

![Ruoli del personale](/static/core/admin/img/help/staff-roles/role-list.webp)

## Come funziona

1. Crei **ruoli** che definiscono un insieme di autorizzazioni (ad es. "Gestore ordini", "Cassiere")
2. Ogni ruolo controlla due tipi di accesso: **autorizzazioni del pannello di amministrazione** e **autorizzazioni POS**
3. **Assegni i ruoli** ai membri del personale dalla loro pagina profilo
4. Le autorizzazioni effettive di un membro del personale sono l'**unione** di tutti i suoi ruoli — se un ruolo concede l'accesso, l'utente lo ha
5. Le autorizzazioni sono **memorizzate nella cache** per le prestazioni e vengono aggiornate automaticamente quando i ruoli cambiano

## Ruoli predefiniti

Spwig include 7 ruoli integrati che coprono le strutture di team più comuni. Questi non possono essere eliminati, ma puoi creare ruoli personalizzati per esigenze più specifiche.

| Ruolo | Accesso | Descrizione |
|------|--------|-------------|
| **Proprietario del negozio** | Admin + POS | Accesso completo a tutto. Per l'amministratore principale del negozio. |
| **Gestore del negozio** | Admin + POS | Operazioni quotidiane — accesso completo a prodotti, ordini, clienti, marketing e ricerca. Solo visualizzazione per design, email, pagamenti e impostazioni. |
| **Redattore di contenuti** | Admin | Gestisce pagine, post del blog, design e media. Solo visualizzazione per i prodotti. |
| **Gestore ordini** | Admin | Gestisce ordini, spedizioni, resi e servizio clienti. Solo visualizzazione per i prodotti. |
| **Gestore marketing** | Admin | Gestisce promozioni, buoni sconto, affiliazioni, fedeltà e programmi di referral. Solo visualizzazione per prodotti, clienti e media. |
| **Cassiere** | Solo POS | Personale POS di prima linea. Può elaborare vendite e verificare i saldi delle carte regalo. Nessun sconto, rimborso o gestione del contante. |
| **Cassiere senior** | Solo POS | Personale POS esperto. Può elaborare rimborsi, applicare sconti (fino al 25%), gestire il contante e chiudere i turni. |

## Creazione di un ruolo personalizzato

Vai a **Impostazioni > Ruoli del personale** e fai clic su **Aggiungi ruolo**.

### Impostazioni generali

| Impostazione | Descrizione |
|---------|-------------|
| **Nome visualizzato** | Il nome del ruolo mostrato nell'admin (ad es. "Personale del magazzino") |
| **Descrizione** | Una breve spiegazione dello scopo di questo ruolo |
| **Ordine di ordinamento** | Controlla l'ordine di visualizzazione nell'elenco dei ruoli |
| **Icona** | Scegli tra 20 icone per identificare visivamente il ruolo |
| **Colore del badge** | Colore utilizzato per i badge dei ruoli (Blu, Verde, Arancione, Rosso, Turchese, Grigio) |
| **Pannello di amministrazione** | Attiva o disattiva se questo ruolo concede l'accesso al backend di amministrazione |
| **Terminali POS** | Attiva o disattiva se questo ruolo concede l'accesso ai terminali POS |

### Categorie di autorizzazioni dell'admin

La scheda delle autorizzazioni dell'admin organizza tutte le funzionalità della piattaforma in 13 categorie. Per ogni categoria, imposti uno di tre livelli di accesso:

- **Nessuno** — Nessun accesso a questa area (gli elementi del menu sono nascosti)
- **Visualizzazione** — Accesso in sola lettura (può vedere i dati ma non modificarli)
- **Completo** — Accesso completo (può visualizzare, creare, modificare ed eliminare)

![Categorie di autorizzazioni](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Categoria | Cosa controlla |
|----------|-----------------|
| **Catalogo prodotti** | Prodotti, categorie, marchi, attributi, scorte, magazzini, asset digitali |
| **Ordini e gestione** | Ordini, rimborsi, resi, spedizioni, configurazione spedizioni |
| **Clienti** | Profili clienti, segmenti, analisi |
| **Contenuto e pagine** | Pagine, articoli blog, annunci, moduli |
| **Progettazione e tema** | Temi, modelli intestazione/piede, menu, token di progettazione, CSS personalizzato |
| **Marketing e promozioni** | Promozioni, buoni, affiliati, fedeltà, riferimenti, feed prodotti |
| **Risorse multimediali** | Immagini, video, cartelle, etichette |
| **Sistema email** | Account email, modelli, coda consegna |
| **Pagamenti e fatturazione** | Provider di pagamento, transazioni, webhook, sottoscrizioni, tassi di cambio |
| **Ricerca** | Impostazioni ricerca, sinonimi, reindirizzamenti, analisi |
| **Impostazioni negozio** | Impostazioni sito, geolocalizzazione, mappature paese, regole aziendali |
| **Gestione punto vendita (POS)** | Terminali POS, turni, movimenti contanti, modelli ricevute |
| **Utenti e ruoli** | Account utenti, ruoli, token API |

Quando un utente ha più ruoli, il livello di accesso **più alto** vince. Ad esempio, se il Ruolo A concede "Visualizza" ai prodotti e il Ruolo B concede "Pieno", l'utente riceve l'accesso "Pieno".

### Flags di autorizzazione POS

Se il ruolo concede l'accesso al POS, la scheda Autorizzazioni POS ti permette di regolare esattamente cosa può fare un operatore del POS. Queste sono distinte dalle autorizzazioni amministrative e vengono verificate al momento del termine del POS.

![Autorizzazioni POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Gruppo | Autorizzazione | Descrizione |
|-------|-----------|-------------|
| **Generale** | Accesso POS | Può utilizzare il sistema POS |
| **Vendite e sconti** | Sconti manuali | Può applicare sconti manuali sugli articoli o sull'intero ordine |
| | Percentuale massima sconto | La percentuale massima di sconto consentita (0–100) |
| | Modifica prezzo | Può modificare i prezzi dei prodotti al momento del pagamento |
| **Rimborsi e annullamenti** | Elabora rimborsi | Può elaborare i rimborsi degli ordini POS |
| | Annulla ordini | Può annullare gli ordini POS del turno corrente |
| **Biglietti da regalo** | Emissione biglietti regalo | Può emettere nuovi biglietti regalo al momento del pagamento |
| | Controllo saldo biglietto regalo | Può verificare il saldo del biglietto regalo |
| **Gestione contanti** | Gestione contanti | Può eseguire operazioni di accredito e debito |
| | Apertura sportello contanti | Può aprire lo sportello contanti senza un acquisto |
| | Chiusura turni | Può chiudere i turni e effettuare la contabilità |
| **Report** | Visualizza report POS | Può visualizzare i report del turno e i riassunti vendite |
| **Inventario** | Aggiustamenti scorte | Può modificare i livelli di scorta (ricezione, danni, ricalcolo, reso) |

Per le autorizzazioni booleane, se **uno qualsiasi** dei ruoli dell'utente le attiva, l'utente le ha. Per la percentuale massima di sconto, il valore **più alto** tra tutti i ruoli si applica.

## Gestione membri dello staff

Vai a **Impostazioni > Gestione staff** per visualizzare e gestire il tuo team.

### Elenco dipendenti

L'elenco dello staff mostra tutti gli utenti con accesso al personale. Per ciascun membro, puoi vedere:
- **Nome ed email**
- **Ruoli assegnati** (visualizzati come badge colorati)
- **Tipo di accesso** - Solo admin, Solo POS, o Entrambi
- **Stato 2FA** - Se l'autenticazione a due fattori è attiva
- **Stato attivo/inesistente**

Usa i filtri per restringere per ruolo, tipo di accesso o stato 2FA.

### Assegnazione ruoli agli utenti

1. Fai clic su un membro dello staff per aprire il suo profilo
2. Nella sezione **Ruoli**, vedrai i card per ciascun ruolo disponibile
3. Fai clic sul pulsante attiva/disattiva su qualsiasi card del ruolo per assegnarlo o rimuoverlo
4. I cambiamenti si applicano immediatamente - non è necessario salvare
5. Il riepilogo **Autorizzazioni efficaci** sottostante mostra il risultato combinato di tutti i ruoli assegnati

### Aggiunta di un nuovo membro dello staff

1. Vai a **Impostazioni > Gestione staff** e fai clic su **Aggiungi membro dello staff**
2. Inserisci l'email, il nome e il cognome dell'utente
3. Imposta una password temporanea
4. Assegna uno o più ruoli
5. L'utente può ora accedere con l'accesso fornito dai propri ruoli

## Clonazione ruoli

Per creare un nuovo ruolo basato su uno esistente:

1.

Apri il ruolo che si desidera copiare
2.

Fai clic su **Copia Ruolo** in fondo alla pagina
3.

Viene creato un nuovo ruolo con tutte le stesse autorizzazioni
4.

Assegnagli un nuovo nome e modifica le autorizzazioni come necessario
5.

Salva il nuovo ruolo

Questo è utile quando hai bisogno di un ruolo simile a uno esistente con piccole differenze — ad esempio, un "Gestore Junior" basato su "Gestore Negozio" ma con meno autorizzazioni.

## Come vengono applicate le autorizzazioni

### Pannello Amministrativo

- **Visibilità del menu** — Le sezioni del lato sinistro vengono nascoste per le categorie in cui l'utente ha accesso "Nessuno"
- **Accesso alla pagina** — Provare a visitare una pagina restrittiva mostra un errore di autorizzazione
- **Vincoli sulle azioni** — Con l'accesso "Visualizza", i pulsanti modifica e elimina vengono nascosti e i salvataggi vengono bloccati
- **Bypass dello staff superuser** — Gli account superuser hanno sempre accesso completo indipendentemente dagli assegni del ruolo
- **Impostazioni riservate** — Solo gli account superuser possono utilizzarle, qualsiasi cosa consenta un ruolo:
  - Dominio e SSL (l'indirizzo web e il certificato di sicurezza del tuo negozio)
  - Browser del database, esecutore di query, backup e destinazioni backup
  - Gestore file e registri di sistema
  - Migrazione dati e sincronizzazione del negozio
  - Indirizzo del server di aggiornamento
- **Gli account proprietari sono protetti** — I dipendenti con accesso "Completo" a Utenti & Ruoli possono gestire altri dipendenti e assegnare i ruoli, ma non possono modificare un account superuser o fare diventare superuser qualcun altro
- **Biblioteca multimediale** — Ogni dipendente può esaminare le immagini. L'upload richiede l'accesso "Completo" a un'area che utilizza le immagini, ad esempio Catalogo o Contenuto. Modificare o eliminare le immagini richiede l'accesso "Completo" a Media.
- **Wizard di configurazione** — Ha bisogno di accesso "Completo" a Impostazioni. I dipendenti senza di esso non vedranno la barra del wizard né il collegamento del menu.

### Ruoli da assegnare solo a persone che si fidano completamente

Alcune categorie sono potenti a "Completo", a causa di ciò che permettono a qualcuno di fare:

- **Utenti & Ruoli** — Può creare ruoli e assegnarli a chiunque, compresi loro stessi, quindi può raggiungere ogni altra categoria
- **Contenuto** e **Progettazione** — Può aggiungere HTML e JavaScript personalizzati al tuo negozio, che viene eseguito per tutti i visitatori, compreso te
- **Sistema & Aggiornamenti** — Può installare componenti e aggiornamenti del piano di sviluppo

Per tutti gli altri, assegna il livello più basso che permette loro di svolgere il loro lavoro.

### Terminale POS

- **Porta d'ingresso** — Solo gli utenti con almeno un ruolo che ha "Terminali POS" abilitati possono accedere al POS
- **Attivatori delle funzionalità** — I pulsanti e le azioni del POS (rimborso, sconto, annullamento, ecc.) vengono visualizzati o nascosti in base alle autorizzazioni POS combinate dell'utente
- **Limite massimo degli sconti** — La percentuale massima di sconto applica un limite fisso su quanto grande possa essere uno sconto applicabile da un operatore del POS
- **Applicazione dell'API** — Tutte le autorizzazioni del POS vengono verificate a livello di API sul lato server, non solo nell'interfaccia utente

## Suggerimenti

- **Inizia con ruoli predefiniti** — I 7 ruoli predefiniti coprono la maggior parte delle strutture del team. Crea ruoli personalizzati solo quando hai bisogno di controlli di accesso più specifici.
- **Usa la funzione di copia** — Quando hai bisogno di un ruolo simile a uno esistente, copialo e modificalo invece di crearlo da zero.
- **Assegna più ruoli quando necessario** — Un dipendente che gestisce sia gli ordini che il marketing può essere assegnato ai ruoli "Gestore Ordini" e "Gestore Marketing". Le autorizzazioni si combinano automaticamente.
- **Separare l'accesso amministrativo e POS** — I cassieri di solito non hanno bisogno di accesso amministrativo, e i dipendenti ufficio non hanno bisogno di accesso POS. Usa i comandi di accesso per tenere tutto in ordine.
- **Impostare i limiti degli sconti per i dipendenti POS** — La percentuale massima di sconto impedisce ai cassieri di applicare sconti eccessivi. Impostala a 0 per nessuno sconto, o a un tetto ragionevole come 10-25% per i dipendenti senior.
- **Revisionare periodicamente i ruoli** — Man mano che il tuo team cresce, effettua un'ispezione degli assegni dei ruoli per assicurarti che i dipendenti abbiano l'accesso minimo necessario per il loro lavoro. Rimuovi i ruoli quando le persone cambiano posizione.
- **Abilitare l'autenticazione a due fattori per ruoli sensibili** — I dipendenti con accesso ai pagamenti, alle impostazioni o alla gestione utenti devono avere l'autenticazione a due fattori abilitata per motivi di sicurezza.