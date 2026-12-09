---
title: Datenbank-Backups
---

Regelmäßige Backups schützen die Daten Ihres Shops — Bestellungen, Kunden, Produkte und Konfiguration — vor Hardwareausfällen, versehentlichen Löschungen und anderen unerwarteten Ereignissen. Das Backup-System von Spwig ermöglicht es Ihnen, Backups auf Abruf zu erstellen, automatische Zeitpläne festzulegen, Backups lokal herunterzuladen, aus jedem gespeicherten Backup wiederherzustellen und Backups an entfernte Speicherziele wie Amazon S3 oder Google Drive zu kopieren.

Navigieren Sie zu **Verwaltung > Systemmetriken** und verwenden Sie die Symbolleistenlinks, um auf die Backup-Tools zuzugreifen.

![System-Dashboard mit Backup-Tools](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Manuelles Backup erstellen

Führen Sie ein Backup jederzeit vor größeren Änderungen durch — wie einem Produktimport, einem Theme-Update oder einem Plattform-Upgrade.

1. Navigieren Sie zu **Verwaltung > Systemmetriken**
2. Klicken Sie in der Symbolleiste auf **Vollständiges Backup erstellen**
3. Geben Sie einen beschreibenden **Namen** für das Backup ein (z. B. `vor-juli-import`)
4. Wählen Sie den **Backup-Typ**:
   - **Vollständiges System** — die Datenbank, alle Mediendateien und die Dateien herunterladbarer Produkte (empfohlen). Wenn es verschlüsselt ist, auch die Servereinstellungen und Schlüssel
   - **Nur Datenbank** — nur Shopdaten, ohne hochgeladene Bilder und Dateien. Verwenden Sie dies, wenn Ihr Shop seine Mediendateien in S3 speichert: Andere Backups enthalten diese nicht
5. Aktivieren Sie optional **Backup verschlüsseln** (siehe [Backups verschlüsseln](#encrypting-backups))
6. Klicken Sie auf **Backup starten**

Spwig erstellt das Backup im Hintergrund. Ein Fortschrittsindikator zeigt die aktuelle Phase an. Wenn es abgeschlossen ist, erscheint das Backup auf der **Wiederherstellung**-Seite mit seiner Dateigröße. Wenn nicht genügend freier Speicherplatz vorhanden ist, stoppt das Backup, bevor es startet, und teilt Ihnen mit, wie viel benötigt wird.

## Backup herunterladen

Sie können jedes abgeschlossene Backup herunterladen, um eine lokale Kopie auf Ihrem Computer zu behalten.

1. Navigieren Sie zu **Verwaltung > Systemmetriken**
2. Klicken Sie in der Symbolleiste auf **Wiederherstellung**
3. Klicken Sie auf die Schaltfläche zum Herunterladen neben dem Backup

Die Backup-Datei wird als komprimiertes Archiv heruntergeladen. Bewahren Sie sie an einem sicheren Ort auf — auf einem separaten Gerät oder in der Cloud-Speicherung — damit Sie eine Kopie unabhängig von Ihrem Server haben. Sie enthält die Details Ihrer Kunden, daher halten Sie sie privat.

## Automatische Backups planen

Automatische Backups werden im Hintergrund ausgeführt, ohne dass Sie etwas tun müssen, sodass Ihre Daten geschützt sind, selbst wenn Sie vergessen, manuelle Backups zu erstellen.

1. Navigieren Sie zu **Verwaltung > Systemmetriken**
2. Klicken Sie auf **Backup-Zeitplan**
3. Aktivieren Sie **Automatische Backups aktivieren**
4. Legen Sie die **Häufigkeit** fest:
   - **Täglich** — wird einmal pro Tag zur von Ihnen angegebenen Zeit ausgeführt
   - **Wöchentlich** — wird einmal pro Woche am von Ihnen gewählten Tag ausgeführt
   - **Monatlich** — wird an einem bestimmten Tag des Monats ausgeführt
5. Legen Sie die **Zeit** fest, zu der das Backup ausgeführt werden soll (Serverzeit, typischerweise UTC — 03:00 Uhr ist eine gute Zeit mit wenig Verkehr)
6. Wählen Sie den **Backup-Typ** (Vollständiges System oder Nur Datenbank)
7. Legen Sie **Aufbewahrungstage** fest — Backups, die älter als diese Anzahl von Tagen sind, werden automatisch gelöscht (Standard: 30 Tage). Das neueste gute Backup wird immer behalten. Ein vollständiges Backup ist etwa so groß wie Ihre Mediendateien, daher können 30 davon einen kleinen Server füllen
8. Aktivieren Sie optional **Backup verschlüsseln**, um die Backup-Datei im Ruhezustand zu verschlüsseln
9. Wenn Sie entfernte Speicherziele konfiguriert haben, wählen Sie diese unter **Entfernte Ziele** aus, um geplante Backups automatisch hochzuladen
10. Klicken Sie auf **Zeitplan speichern**

Der Zeitstempel für die **Nächste Ausführung** wird sofort aktualisiert und zeigt an, wann das nächste automatische Backup stattfinden wird.

## Backups verschlüsseln

Ein verschlüsseltes Backup kann nur mit Ihrem Backup-Passwort geöffnet werden. Wir empfehlen dies, insbesondere wenn Sie Backups herunterladen oder an entfernte Speicherorte senden. Nur verschlüsselte Backups enthalten die Servereinstellungen und Schlüssel, die ein neuer Server benötigt, um Ihre gespeicherten Zahlungs- und E-Mail-Passwörter zu lesen.

1.

Fügen Sie eine Zeile zur `.env`-Datei auf Ihrem Server hinzu: `BACKUP_PASSPHRASE=` gefolgt von einem langen Passwort
2.

Wenden Sie die Änderung an.

Führen Sie im Ordner, der die `.env`-Datei enthält, normalerweise `/opt/spwig`, `docker compose up -d && docker compose restart nginx` aus.

Nur den Store neu zu starten, reicht nicht aus, da die `.env`-Datei dabei nicht erneut eingelesen wird.

Der Store ist für ein oder zwei Minuten nicht verfügbar
3. **Bewahren Sie eine Kopie des Passworts an einem anderen Ort als auf dem Server auf.** Ohne dieses Passwort kann niemand Ihre verschlüsselten Backups öffnen, auch nicht der Spwig-Support

Sie können ein verschlüsseltes Backup ohne Spwig öffnen: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Wiederherstellung aus einem Backup

Bei der Wiederherstellung werden Ihre aktuellen Store-Daten durch den Inhalt eines Backups ersetzt. Verwenden Sie diese Funktion, um Datenverluste zu beheben oder unerwünschte Änderungen rückgängig zu machen.

> **Wichtig:** Bei der Wiederherstellung werden alle aktuellen Daten durch die Daten des Backups ersetzt. Während der Wiederherstellung wird Ihr Store in den Wartungsmodus versetzt. Informieren Sie Ihr Team, bevor Sie eine Wiederherstellung durchführen.

1. Navigieren Sie zu **Verwaltung > Systemmetriken**
2. Klicken Sie in der Symbolleiste auf **Wiederherstellen**
3. Die Wiederherstellungsliste zeigt alle verfügbaren Backups mit ihren Daten und Größen an
4. Klicken Sie neben dem Backup, das Sie verwenden möchten, auf **Wiederherstellen**
5. Wählen Sie aus, ob Sie die Datenbank oder die Mediendateien überspringen möchten
6. Geben Sie `RESTORE` ein und klicken Sie auf **Wiederherstellung starten**

Spwig schließt den Store, einschließlich seiner API und Hintergrundjobs, sodass keine neuen Bestellungen oder Zahlungen eintreffen. Es erstellt ein Sicherheitsbackup des aktuellen Stores, damit Sie die Wiederherstellung rückgängig machen können. Anschließend lädt es Ihr Backup in eine zweite Datenbank und wechselt nur dann zu dieser, wenn der Vorgang erfolgreich war. Falls etwas vor dem Wechsel fehlschlägt, bleiben die Daten Ihres Stores unverändert und der Store wird wieder geöffnet.

Gut zu wissen:

- Bestellungen, die nach der Erstellung des Backups aufgegeben wurden, befinden sich nicht im wiederhergestellten Store. Sie befinden sich im Sicherheitsbackup
- Zahlungen, die seit dem Backup eingegangen sind, befinden sich ebenfalls nicht im wiederhergestellten Store, und Ihr Zahlungsdienstleister wird sie nicht erneut melden. Vergleichen Sie die Zahlungen im Dashboard Ihres Dienstleisters mit Ihren Bestellungen, beginnend mit dem Datum des Backups
- Bilder, die nach dem Backup hinzugefügt wurden, werden beibehalten
- Alle Benutzer müssen sich erneut anmelden
- **Automatische Jobs bleiben pausiert**, bis Sie sie wieder aktivieren: Abo-Zahlungen, Auszahlungen, geplante Kampagnen, Customer Journeys, Geschenkkarten-E-Mails und Erinnerungen. Der wiederhergestellte Store weiß nicht, was er nach der Erstellung des Backups getan hat, und würde es erneut tun. Auf jeder Admin-Seite wird ein Hinweis mit einem Link angezeigt, der Ihnen mitteilt, was Sie zuerst prüfen sollten. Abonnements bleiben so, wie sie heute sind, nicht so, wie sie im Backup waren: Ein Abo, das seitdem bezahlt, pausiert oder storniert wurde, wird nicht erneut berechnet. Der Hinweis listet diejenigen auf, die storniert oder pausiert wurden, sodass Sie alle, die versehentlich gestoppt wurden, wieder aktivieren können. Falls ein Kunde seine Karte oder Add-ons nach dem Backup geändert hat, prüfen Sie sein Abonnement, bevor Sie die Jobs wieder aktivieren
- Einige E-Mails können ein zweites Mal versendet werden: solche, die zum Zeitpunkt der Backup-Erstellung auf den Versand warteten, sowie „Wieder verfügbar“-Mitteilungen
- Die Servereinstellungen im Backup werden nicht angewendet. Sie dienen der Einrichtung eines neuen Servers
- Die ersetzte Datenbank bleibt bis zu 7 Tage auf dem Server, falls etwas fehlt. Der Spwig-Support kann Ihnen helfen, darin nachzusehen
- Die Wiederherstellungsseite zeigt an, wie die letzte Wiederherstellung ausgegangen ist. Falls dort steht, dass der Store neu gestartet werden muss, führen Sie `docker compose restart` im Ordner des Stores aus

### Wiederherstellung auf einem neuen Server

1. Installieren Sie dieselbe Version von Spwig oder eine neuere
2. Wenn das Backup verschlüsselt ist, öffnen Sie es und suchen Sie `config/keys.env`. Verwenden Sie seine Zeilen, um dieselben Zeilen in der `.env`-Datei des neuen Servers zu ersetzen, und führen Sie dann `docker compose up -d && docker compose restart nginx` aus. Ohne diese können gespeicherte Zahlungs- und E-Mail-Passwörter nicht gelesen werden
3. Kopieren Sie die Backup-Datei in den `celery`-Container, z. B. `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Führen Sie `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz` aus. Abonnements, die nach der Erstellung des Backups gelöscht wurden, sind wieder aktiv: Stornieren Sie sie, bevor Sie die automatischen Jobs wieder aktivieren
5. Starten Sie den Store mit `docker compose restart` neu
6. Vergleichen Sie Zahlungen, Erstattungen und Auszahlungen seit dem Backup mit Ihrem Zahlungsdienstleister und aktivieren Sie dann die automatischen Jobs im Adminbereich
7. Aktivieren Sie Ihre Lizenz erneut und installieren Sie Ihre Zahlungs-, Versand- und Theme-Add-ons erneut aus dem Marketplace

Stellen Sie nur eine Sicherungsdatei wieder her, der Sie vertrauen.

Eine von einer anderen Person erstellte Datei könnte alles in Ihrem Shop ändern.

## Einrichten der Fernspeicherung

Die Fernspeicherung kopiert Ihre Sicherungen automatisch an einen externen Speicherort – Amazon S3, Google Drive, Dropbox oder einen SFTP-Server. Dies schützt Sie vor serverseitigen Ausfällen.

1. Navigieren Sie zu **Verwaltung > Systemmetriken**
2. Klicken Sie auf **Fernspeicherung**
3. Klicken Sie auf **Ziel hinzufügen**
4. Der Einrichtungswizard führt Sie durch drei Schritte:
   - **Schritt 1**: Wählen Sie Ihren Speichertyp (S3, Google Drive, Dropbox oder SFTP)
   - **Schritt 2**: Geben Sie die Zugangsdaten für Ihren gewählten Anbieter ein (Details siehe unten)
   - **Schritt 3**: Benennen Sie das Ziel und testen Sie die Verbindung
5. Nach dem bestandenen Verbindungstest klicken Sie auf **Speichern**

### Amazon S3 (und S3-kompatible Dienste)

Sie benötigen:
- **Access Key ID** und **Secret Access Key** von Ihrem AWS-IAM-Benutzer
- **Bucket-Name** – der S3-Bucket, in den die Sicherungen hochgeladen werden sollen
- **Region** – die AWS-Region, in der sich der Bucket befindet (z. B. `us-east-1`)
- Optional ein **Präfix** (Pfad innerhalb des Buckets, z. B. `spwig-backups/`)

S3-kompatible Dienste (Backblaze B2, Wasabi, MinIO usw.) funktionieren auf dieselbe Weise – geben Sie die benutzerdefinierte Endpunkt-URL ein, wenn Sie dazu aufgefordert werden.

### Google Drive

Klicken Sie im Schritt für die Zugangsdaten auf **Mit Google verbinden**. Spwig öffnet ein Google-OAuth-Fenster – melden Sie sich an und erteilen Sie die Berechtigung zum Hochladen von Dateien. Es müssen keine Zugangsdaten manuell kopiert werden.

### Dropbox

Klicken Sie im Schritt für die Zugangsdaten auf **Mit Dropbox verbinden**. Melden Sie sich bei Dropbox an und genehmigen Sie den Zugriff. Sicherungen werden in einen `Apps/Spwig`-Ordner in Ihrer Dropbox hochgeladen.

### SFTP

Sie benötigen:
- **Hostname** Ihres SFTP-Servers
- **Port** (Standard: 22)
- **Benutzername** und **Passwort** (oder SSH-Privatschlüssel)
- **Ferner Pfad** – das Verzeichnis auf dem Server, in das die Sicherungen hochgeladen werden sollen

### Ein Ziel als Standard festlegen

Auf der Seite **Fernspeicherung** klicken Sie auf den Schalter neben einem beliebigen Ziel, um es als **Standard** zu festzulegen. Das Standardziel erhält automatisch jede Sicherung – manuell und geplant – ohne dass Sie es jedes Mal auswählen müssen.

## Tipps

- Führen Sie vor jeder wesentlichen Änderung eine manuelle Sicherung durch: Produktimporte, Theme-Änderungen, Plattform-Upgrades oder Rabattaktionen
- Planen Sie tägliche Sicherungen zu Zeiten mit geringem Verkehr (z. B. 03:00 Uhr), um Leistungseinbußen zu minimieren
- Richten Sie mindestens ein Ziel für die Fernspeicherung ein, damit Sicherungen erhalten bleiben, selbst wenn der Server selbst ein Problem hat
- Die Einstellung **Aufbewahrungstage** steuert, wie lange lokale Sicherungen aufbewahrt werden – 30 Tage ist für die meisten Shops ein sinnvoller Standardwert, erhöhen Sie ihn jedoch, wenn der Speicherplatz es zulässt
- Prüfen Sie nach einer Wiederherstellung einige Bestellungen und Produkte, um sicherzustellen, dass die Daten korrekt aussehen