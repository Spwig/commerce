---
title: Ruoli e permessi del personale
---

I ruoli del personale ti consentono di controllare esattamente cosa ogni membro del team può visualizzare ed eseguire, sia nel pannello di amministrazione che nel terminale POS. Definisci ruoli con permessi specifici, quindi assegnali ai membri del personale. Un utente può avere più ruoli e i suoi permessi effettivi sono la combinazione di tutti i ruoli assegnati.

![Ruoli del personale](/static/core/admin/img/help/staff-roles/role-list.webp)

## Come funziona

1. Crei **ruoli** che definiscono un insieme di permessi (ad esempio, "Gestore ordini", "Cassiere")
2. Ogni ruolo controlla due tipi di accesso: **permessi del pannello di amministrazione** e **permessi POS**
3. **Assegni i ruoli** ai membri del personale dalla loro pagina profilo
4. I permessi effettivi di un membro del personale sono l'**unione** di tutti i suoi ruoli: se un ruolo concede l'accesso, l'utente lo ha
5. I permessi sono **memorizzati nella cache** per le prestazioni e vengono aggiornati automaticamente quando i ruoli cambiano

## Ruoli predefiniti

Spwig include 7 ruoli integrati che coprono le strutture di team più comuni. Questi non possono essere eliminati, ma puoi creare ruoli personalizzati per esigenze più specifiche.

| Ruolo | Accesso | Descrizione |
|------|--------|-------------|
| **Proprietario del negozio** | Admin + POS | Accesso completo a tutto. Per l'amministratore principale del negozio. |
| **Gestore del negozio** | Admin + POS | Operazioni quotidiane: accesso completo a prodotti, ordini, clienti, marketing e ricerca. Solo visualizzazione per design, email, pagamenti e impostazioni. |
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
| **Nome visualizzato** | Il nome del ruolo mostrato nell'area di amministrazione (ad esempio, "Personale del magazzino") |
| **Descrizione** | Una breve spiegazione dello scopo di questo ruolo |
| **Ordine di visualizzazione** | Controlla l'ordine di visualizzazione nell'elenco dei ruoli |
| **Icona** | Scegli tra 20 icone per identificare visivamente il ruolo |
| **Colore del badge** | Colore utilizzato per i badge dei ruoli (Blu, Verde, Arancione, Rosso, Turchese, Grigio) |
| **Pannello di amministrazione** | Attiva o disattiva se questo ruolo concede l'accesso al backend di amministrazione |
| **Terminali POS** | Attiva o disattiva se questo ruolo concede l'accesso ai terminali POS |

### Categorie di permessi di amministrazione

La scheda dei permessi di amministrazione organizza tutte le funzionalità della piattaforma in 13 categorie. Per ogni categoria, imposti uno di tre livelli di accesso:

- **Nessuno** — Nessun accesso a questa area (gli elementi del menu sono nascosti)
- **Visualizzazione** — Accesso in sola lettura (può visualizzare i dati ma non modificarli)
- **Completo** — Accesso completo (può visualizzare, creare, modificare ed eliminare)

![Categorie di permessi](/static/core/admin/img/help/staff-roles/permission-categories.webp)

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

### Flag di autorizzazione POS

Se il ruolo concede l'accesso POS, la scheda Autorizzazioni POS ti permette di regolare esattamente cosa può fare un operatore POS. Queste sono distinte dalle autorizzazioni amministrative e vengono verificate al momento del termine POS.

![Autorizzazioni POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Gruppo | Autorizzazione | Descrizione |
|-------|-----------|-------------|
| **Generale** | Accesso POS | Può utilizzare il sistema POS |
| **Vendite e sconti** | Sconti manuali | Può applicare sconti manuali su singolo articolo o sull'intero ordine |
| | Percentuale massima sconto | La percentuale massima di sconto consentita (0–100) |
| | Modifica prezzo | Può modificare i prezzi dei prodotti al momento del pagamento |
| **Rimborsi e annullamenti** | Processa rimborsi | Può gestire i rimborsi sugli ordini POS |
| | Annulla ordini | Può annullare gli ordini POS del turno corrente |
| **Biglietti da regalo** | Emissione biglietti regalo | Può emettere nuovi biglietti regalo al momento del pagamento |
| | Controllo saldo biglietto regalo | Può verificare il saldo dei biglietti regalo |
| **Gestione contanti** | Gestione contanti | Può eseguire operazioni di accredito e debito |
| | Apri cassa | Può aprire la cassa senza un acquisto |
| | Chiudi i turni | Può chiudere i turni e effettuare la contabilità |
| **Report** | Visualizza report POS | Può visualizzare report del turno e sintesi vendite |
| **Inventario** | Aggiustamenti scorte | Può modificare i livelli di scorta (ricezione, danni, ricalcolo, reso) |

Per le autorizzazioni booleane, se **uno qualsiasi** dei ruoli dell'utente è abilitato, l'utente ha quell'autorizzazione. Per la percentuale massima di sconto, il valore **più alto** tra tutti i ruoli si applica.

## Gestione membri dello staff

Vai a **Impostazioni > Gestione personale** per visualizzare e gestire il tuo team.

### Elenco dipendenti

L'elenco dei dipendenti mostra tutti gli utenti con accesso staff. Per ciascun membro, puoi vedere:
- **Nome ed email**
- **Ruoli assegnati** (visualizzati come badge colorati)
- **Tipo di accesso** — Solo admin, Solo POS, o Entrambi
- **Stato 2FA** — Se l'autenticazione a due fattori è abilitata
- **Stato Attivo/Non attivo**

Usa i filtri per restringere per ruolo, tipo di accesso o stato 2FA.

### Assegnazione ruoli ai dipendenti

1. Fai clic su un dipendente per aprire il profilo
2. Nella sezione **Ruoli**, vedrai i card per ciascun ruolo disponibile
3. Fai clic sul pulsante attiva/disattiva su qualsiasi card del ruolo per assegnarlo o rimuoverlo
4. I cambiamenti si applicano immediatamente — non è necessario salvare
5. Il riepilogo **Autorizzazioni efficaci** sottostante mostra il risultato combinato di tutti i ruoli assegnati

### Aggiunta di un nuovo dipendente

1. Vai a **Impostazioni > Gestione personale** e fai clic su **Aggiungi dipendente**
2. Inserisci l'email, il nome e cognome dell'utente
3. Imposta una password temporanea
4. Assegna uno o più ruoli
5. L'utente può ora accedere con l'accesso fornito dai propri ruoli

## Clonazione ruoli

Per creare un nuovo ruolo basato su uno esistente:

1.

Apri il ruolo che desideri duplicare
2.

Clicca su **Duplica ruolo** in fondo alla pagina
3.

Viene creato un nuovo ruolo con tutti gli stessi permessi
4.

Rinominalo e regola i permessi secondo le necessità
5.

Salva il nuovo ruolo

Questa funzione è utile quando hai bisogno di un ruolo simile a uno esistente, con lievi differenze — ad esempio, un "Responsabile Junior" basato su "Responsabile Negozio" ma con meno permessi.

## Come vengono applicati i permessi

### Pannello di amministrazione

- **Visibilità del menu** — Le sezioni della barra laterale sono nascoste per le categorie in cui l'utente ha accesso "Nessuno"
- **Accesso alle pagine** — Il tentativo di visitare una pagina riservata mostra un errore di autorizzazione
- **Limitazioni delle azioni** — Con accesso "Visualizzazione", i pulsanti di modifica ed eliminazione sono nascosti e le azioni di salvataggio sono bloccate
- **Bypass per superutente** — Gli account superutente hanno sempre accesso completo, indipendentemente dagli assegnazioni di ruolo
- **Impostazioni solo per il proprietario** — Dominio e SSL (l'indirizzo web del tuo negozio e il certificato di sicurezza) possono essere gestiti solo dagli account superutente. Nessun ruolo lo concede, indipendentemente dai livelli di permesso.
- **Wizard di configurazione** — Richiede accesso "Completo" alle Impostazioni. Il personale senza tale accesso non vede la barra del wizard né il link nel menu.

### Terminale POS

- **Controllo accesso** — Solo gli utenti con almeno un ruolo che ha "Terminali POS" abilitato possono accedere al POS
- **Attivazione funzionalità** — I pulsanti e le azioni POS (rimborso, sconto, annullamento, ecc.) vengono mostrati o nascosti in base ai permessi POS combinati dell'utente
- **Limite di sconto** — La percentuale massima di sconto impone un limite rigido sulla grandezza dello sconto che un operatore POS può applicare
- **Applicazione via API** — Tutti i permessi POS vengono verificati lato server a livello API, non solo nell'interfaccia utente

## Suggerimenti

- **Inizia con i ruoli predefiniti** — I 7 ruoli integrati coprono la maggior parte delle strutture di team. Crea ruoli personalizzati solo quando hai bisogno di controlli di accesso più specifici.
- **Usa la funzione di duplicazione** — Quando hai bisogno di un ruolo simile a uno esistente, duplicalo e regolalo anziché crearlo da zero.
- **Assegna più ruoli se necessario** — Un membro del personale che gestisce sia gli ordini che il marketing può essere assegnato sia al ruolo "Responsabile Ordini" che a "Responsabile Marketing". I permessi si combinano automaticamente.
- **Separa l'accesso admin e POS** — I cassieri in genere non hanno bisogno di accesso admin, e il personale d'ufficio non ha bisogno di accesso POS. Usa le opzioni di accesso per mantenere le cose ordinate.
- **Imposta limiti di sconto per il personale POS** — La percentuale massima di sconto impedisce ai cassieri di applicare sconti eccessivi. Impostala a 0 per nessun sconto, o a un limite ragionevole come 10–25% per il personale senior.
- **Rivedi i ruoli periodicamente** — Man mano che il tuo team cresce, esegui un audit delle assegnazioni di ruolo per assicurarti che il personale abbia l'accesso minimo necessario per il loro lavoro. Rimuovi i ruoli quando le persone cambiano posizione.
- **Abilita 2FA per i ruoli sensibili** — Il personale con accesso a pagamenti, impostazioni o gestione utenti dovrebbe avere l'autenticazione a due fattori abilitata per la sicurezza.