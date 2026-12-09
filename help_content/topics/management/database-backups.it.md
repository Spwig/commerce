---
title: Backup del database
---

I backup regolari proteggono i dati del tuo negozio — ordini, clienti, prodotti e configurazione — da guasti hardware, cancellazioni accidentali e altri eventi imprevisti. Il sistema di backup di Spwig ti permette di creare backup su richiesta, impostare piani automatici, scaricare backup localmente, ripristinare da qualsiasi backup salvato e copiare backup su destinazioni di archiviazione remota come Amazon S3 o Google Drive.

Vai a **Gestione > Metriche di sistema** e usa i collegamenti della barra degli strumenti per accedere agli strumenti di backup.

![Dashboard del sistema con strumenti di backup](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Creazione di un backup manuale

Esegui un backup in qualsiasi momento prima di apportare modifiche significative — ad esempio un importazione di prodotti, un aggiornamento del tema o un aggiornamento della piattaforma.

1. Vai a **Gestione > Metriche di sistema**
2. Clicca **Crea backup completo** dalla barra degli strumenti
3. Inserisci un **Nome** descrittivo per il backup (es. `prima-dell-importazione-di-luglio`)
4. Scegli un **Tipo di backup**:
   - **Intero sistema** — il database, tutti i file multimediali e i file dei prodotti scaricabili (consigliato). Se è crittografato, anche le impostazioni e le chiavi del server
   - **Solo database** — dati del negozio, senza immagini e file caricati. Usa questo se il tuo negozio tiene i file multimediali su S3: altri backup non includono questi file
5. Facoltativamente attiva **Crittografa backup** (vedi [Crittografia backup](#crittografia-backup))
6. Clicca **Avvia backup**

Spwig crea l'backup in background. Un indicatore del progresso mostra lo stato corrente. Quando è completato, l'backup appare nella pagina **Ripristino** con la dimensione del file. Se non c'è spazio sufficiente sul disco, l'backup si ferma prima di iniziare e ti dice quanto spazio serve.

## Scaricamento di un backup

Puoi scaricare qualsiasi backup completato per conservare una copia locale sul tuo computer.

1. Vai a **Gestione > Metriche di sistema**
2. Clicca **Ripristino** dalla barra degli strumenti
3. Clicca il pulsante di scarica accanto all'backup

Il file di backup viene scaricato come archivio compresso. Conservalo in un luogo sicuro — su un dispositivo diverso o su uno spazio di archiviazione cloud — in modo da avere una copia indipendente dal tuo server. Contiene i dettagli dei tuoi clienti, quindi mantienilo privato.

## Programmazione di backup automatici

I backup automatici vengono eseguiti in background senza alcuna azione da parte tua, quindi i tuoi dati sono protetti anche se dimentichi di creare backup manuali.

1. Vai a **Gestione > Metriche di sistema**
2. Clicca **Pianifica backup**
3. Seleziona **Abilita backup automatici**
4. Imposta la **Frequenza**:
   - **Giornaliero** — eseguito una volta al giorno all'ora specificata
   - **Settimanale** — eseguito una volta a settimana nel giorno scelto
   - **Mensile** — eseguito in un giorno specifico del mese
5. Imposta l'**Ora** in cui deve essere eseguito il backup (orario del server, in genere UTC — 03:00 AM è un buon momento a basso traffico)
6. Scegli il **Tipo di backup** (Intero sistema o Solo database)
7. Imposta i **Giorni di conservazione** — i backup più vecchi di questo numero di giorni vengono eliminati automaticamente (valore predefinito: 30 giorni). L'ultimo backup valido viene sempre conservato. Un backup completo ha dimensioni paragonabili ai file multimediali, quindi 30 di essi possono riempire un piccolo server
8. Facoltativamente, seleziona **Crittografa backup** per crittografare il file di backup inattivo
9. Se hai configurato destinazioni di archiviazione remota, selezionale sotto **Destinazioni remote** per caricare automaticamente i backup pianificati
10. Clicca **Salva pianificazione**

Il timestamp **Prossimo avvio** viene aggiornato immediatamente e mostra quando avverrà il prossimo backup automatico.

## Crittografia backup

Un backup crittografato può essere aperto solo con la tua frase d'accesso per il backup. Lo consigliamo, e lo consigliamo ancor di più se scarichi backup o li invii a destinazioni di archiviazione remota. Solo i backup crittografati contengono le impostazioni e le chiavi del server, che un nuovo server ha bisogno per leggere le tue password di pagamento e email salvate.

1.
Aggiungi una riga al file `.env` sul tuo server: `BACKUP_PASSPHRASE=` seguito da una frase d'accesso lunga
2.
Applica il cambiamento.

Nella cartella che contiene il file `.env`, di solito `/opt/spwig`, esegui `docker compose up -d && docker compose restart nginx`.

Riavviare solo lo store non è sufficiente, perché non rilegge il file `.env`.

Lo store sarà non disponibile per uno o due minuti
3. **Conserva una copia della passphrase in un luogo diverso dal server.** Senza di essa, nessuno potrà aprire i tuoi backup crittografati, incluso il supporto Spwig

Puoi aprire un backup crittografato senza Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Ripristino da un backup

Il ripristino sostituisce i dati correnti del tuo store con il contenuto di un backup. Usa questa funzione per recuperare da una perdita di dati o per annullare modifiche indesiderate.

> **Importante:** Il ripristino sostituirà tutti i dati correnti con i dati del backup. Il tuo store verrà messo in modalità manutenzione durante il ripristino. Avvisa il tuo team prima di eseguire un ripristino.

1. Vai su **Gestione > Metriche di sistema**
2. Clicca su **Ripristina** dalla barra degli strumenti
3. L'elenco dei ripristini mostra tutti i backup disponibili con le relative date e dimensioni
4. Clicca su **Ripristina** accanto al backup che desideri utilizzare
5. Scegli se saltare il database o i file multimediali
6. Digita `RESTORE`, quindi clicca su **Avvia ripristino**

Spwig chiude lo store, inclusa la sua API e i lavori in background, in modo che non vengano effettuati nuovi ordini o pagamenti. Esegue un backup di sicurezza dello store corrente, in modo da poter annullare il ripristino. Quindi carica il tuo backup in un secondo database e passa ad esso solo quando ciò ha avuto successo. Se qualcosa fallisce prima dello switch, i dati del tuo store rimarranno invariati e lo store si riaprirà.

Buono da sapere:

- Gli ordini effettuati dopo la creazione del backup non sono presenti nello store ripristinato. Si trovano nel backup di sicurezza
- I pagamenti effettuati dal backup in poi non sono presenti nemmeno nello store ripristinato, e il tuo provider di pagamento non li riporterà. Confronta i pagamenti nel dashboard del tuo provider con i tuoi ordini, a partire dalla data del backup
- Le immagini aggiunte dopo il backup vengono mantenute
- Tutti dovranno accedere di nuovo
- **I lavori automatici restano in pausa** finché non li riprendi: pagamenti degli abbonamenti, pagamenti in uscita, campagne pianificate, percorsi clienti, email delle carte regalo e promemoria. Lo store ripristinato non sa cosa ha fatto dopo la creazione del backup e lo rifarebbe. Ogni pagina di amministrazione mostra un avviso con un link che ti dice cosa controllare per primo. Gli abbonamenti restano come sono oggi, non come erano nel backup: uno che è stato pagato, messo in pausa o annullato in seguito non verrà addebitato di nuovo. L'avviso elenca quelli che sono stati annullati o messi in pausa, in modo da poter riattivare quelli che sono stati interrotti per errore. Se un cliente ha cambiato la sua carta o i servizi aggiuntivi dopo il backup, controlla il suo abbonamento prima di riprendere
- Alcune email possono essere inviate una seconda volta: quelle che erano in attesa di invio al momento della creazione del backup e i messaggi di disponibilità
- Le impostazioni del server nel backup non vengono applicate. Sono lì per la configurazione di un nuovo server
- Il database sostituito resta sul server per un massimo di 7 giorni, nel caso in cui mancasse qualcosa. Il supporto Spwig può aiutarti a cercarci dentro
- La pagina Ripristino mostra come è terminato l'ultimo ripristino. Se indica di riavviare lo store, esegui `docker compose restart` nella cartella dello store

### Ripristino su un nuovo server

1. Installa la stessa versione di Spwig, o una più recente
2. Se il backup è crittografato, aprilo e trova `config/keys.env`. Usa le sue righe per sostituire le stesse righe nel `.env` del nuovo server, quindi esegui `docker compose up -d && docker compose restart nginx`. Senza di esse, le password di pagamento e email salvate non possono essere lette
3. Copia il file di backup nel container `celery`, ad esempio `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Esegui `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Gli abbonamenti che sono stati eliminati dopo la creazione del backup sono attivi di nuovo: annullali prima di riprendere i lavori automatici
5. Riavvia lo store con `docker compose restart`
6. Confronta i pagamenti, i rimborsi e i pagamenti in uscita dal backup in poi con il tuo provider di pagamento, quindi riprendi i lavori automatici nell'area di amministrazione
7. Riattiva la tua licenza e reinstalla i tuoi add-on di pagamento, spedizione e tema dal marketplace

Ripristina solo un file di backup di cui ti fidi.

Un file creato da qualcun altro potrebbe modificare qualsiasi cosa nel tuo negozio.

## Configurazione dello storage remoto

Lo storage remoto copia automaticamente i tuoi backup su una destinazione esterna — Amazon S3, Google Drive, Dropbox o un server SFTP. Questo ti protegge da guasti a livello di server.

1. Vai su **Gestione > Metriche di sistema**
2. Clicca su **Storage remoto**
3. Clicca su **Aggiungi destinazione**
4. La procedura guidata ti guiderà attraverso tre passaggi:
   - **Passaggio 1**: Scegli il tipo di storage (S3, Google Drive, Dropbox o SFTP)
   - **Passaggio 2**: Inserisci le credenziali per il provider scelto (vedi dettagli qui sotto)
   - **Passaggio 3**: Dà un nome alla destinazione e testa la connessione
5. Dopo che il test della connessione ha esito positivo, clicca su **Salva**

### Amazon S3 (e servizi compatibili con S3)

Avrai bisogno di:
- **Access Key ID** e **Secret Access Key** dal tuo utente IAM AWS
- **Nome del bucket** — il bucket S3 su cui caricare i backup
- **Regione** — la regione AWS in cui si trova il bucket (es. `us-east-1`)
- Facoltativamente un **Prefisso** (percorso della cartella all'interno del bucket, es. `spwig-backups/`)

I servizi compatibili con S3 (Backblaze B2, Wasabi, MinIO, ecc.) funzionano allo stesso modo — inserisci l'URL dell'endpoint personalizzato quando richiesto.

### Google Drive

Clicca su **Connetti con Google** nel passaggio delle credenziali. Spwig apre una finestra di Google OAuth — accedi e concedi il permesso di caricare file. Non è necessario copiare manualmente le credenziali.

### Dropbox

Clicca su **Connetti con Dropbox** nel passaggio delle credenziali. Accedi a Dropbox e approva l'accesso. I backup vengono caricati in una cartella `Apps/Spwig` nel tuo Dropbox.

### SFTP

Avrai bisogno di:
- **Nome host** del tuo server SFTP
- **Porta** (predefinita: 22)
- **Nome utente** e **Password** (o chiave privata SSH)
- **Percorso remoto** — la directory sul server su cui caricare i backup

### Impostazione di una destinazione come predefinita

Nella pagina **Storage remoto**, clicca sull'interruttore accanto a qualsiasi destinazione per renderla **predefinita**. La destinazione predefinita riceve automaticamente ogni backup — manuale e programmato — senza bisogno di selezionarla ogni volta.

## Suggerimenti

- Esegui un backup manuale prima di ogni modifica significativa: importazioni di prodotti, modifiche al tema, aggiornamenti della piattaforma o campagne di sconto
- Programma backup giornalieri in un orario a basso traffico (es. 03:00) per minimizzare qualsiasi impatto sulle prestazioni
- Configura almeno una destinazione di storage remoto in modo che i backup sopravvivano anche se il server stesso ha un problema
- L'impostazione **Giorni di conservazione** controlla per quanto tempo i backup locali vengono mantenuti — 30 giorni è un valore predefinito ragionevole per la maggior parte dei negozi, ma aumentalo se lo spazio di archiviazione lo consente
- Dopo un ripristino, controlla alcuni ordini e prodotti per confermare che i dati siano corretti