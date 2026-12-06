---
title: Verwalten von Kundenkonten
---

Kundenkonten ermöglichen Händlern, Kundendaten, Bestellverlauf und Präferenzen zu verfolgen. Navigieren Sie in der Admin-Leiste zu **Kunden > Alle Kunden**, um Kundenkonten zu verwalten.

![Kunde hinzufügen](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Kundenkonten und Kundenprofile verstehen

**Kundenkonten** sind die Anmeldeinformationen (E-Mail/Passwort), die im User-Modell gespeichert werden. **Kundenprofile** speichern zusätzliche Kundendaten wie Telefonnummer, Geburtsdatum, Präferenzen und Analysedaten. Zu jedem Kundenkonto gehört ein entsprechendes Profil, in dem diese erweiterten Daten gespeichert werden.

Wenn Sie Kunden im Adminbereich verwalten, arbeiten Sie mit Kundenprofilen, die im Hintergrund mit User-Konten verknüpft sind.

## Alle Kunden anzeigen

Die Kundenliste zeigt alle registrierten Kunden mit wichtigen Kennzahlen:

| Spalte | Beschreibung |
|--------|-------------|
| **User** | Name und E-Mail-Adresse des Kunden |
| **Affiliate-Status** | Ob der Kunde auch ein Affiliate-Partner ist |
| **Kundenwert** | Gesamtbetrag, den der Kunde ausgegeben hat (farbcodiert) |
| **Kundensegment** | RFM-Segment (Champion, Loyal, At Risk usw.) |
| **Bestellungen gesamt** | Anzahl der abgeschlossenen Bestellungen |
| **Tage seit letzter Bestellung** | Aktualität des letzten Kaufs |
| **VIP-Kunde** | Abzeichen, wenn der Kunde als VIP markiert ist |

### Kunden filtern

Verwenden Sie die Filterleiste, um die Liste einzugrenzen:

- **Kontotyp** — Gast oder Registriert
- **Affiliate-Status** — Ist Affiliate, Kein Affiliate, Affiliate ausstehend, Aktiv, Ausgesetzt, Abgelehnt
- **Dashboard-Layout** — Bevorzugtes Dashboard-Layout des Kunden
- **Erstellt am** — Filter nach Registrierungsdatum

### Kunden suchen

Verwenden Sie die Suchleiste, um Kunden zu finden nach:
- Benutzername
- E-Mail-Adresse
- Vorname
- Nachname
- Telefonnummer

### Massenaktionen

Wählen Sie einen oder mehrere Kunden aus und verwenden Sie das **Aktion**-Dropdown-Menü, um Massenoperationen anzuwenden:

- **Kundenkennzahlen aktualisieren** — Berechnet Analysedaten, LTV und RFM-Scores für die ausgewählten Kunden neu
- **Kundendaten exportieren** — Lädt eine CSV-Datei mit Profil-, Bestell- und Analysedaten herunter
- **In Affiliate umwandeln** — Erstellt ein Affiliate-Profil für die ausgewählten Kunden (ausstehende Prüfung)
- **Aktivierungseinladungs-E-Mail senden** — Sendet eine E-Mail zur Umwandlung von Gast- in registrierte Konten an ausgewählte Gastkonten

## Kundendetails anzeigen

Klicken Sie auf den Namen eines Kunden, um sein vollständiges Profil anzuzeigen. Die Kundendetailseite zeigt:

![Kundendetail](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Abschnitt Kundendaten

Grundlegende Kontaktdaten und Kontostatus:
- **User** — Link zum zugrunde liegenden User-Konto
- **Telefon** — Telefonnummer des Kunden
- **Geburtsdatum** — Für Altersverifikation und Geburtstagsaktionen

### B2B / Unternehmensinformationen

Für Geschäftskunden können Sie Folgendes erfassen:
- **Firmenname** — Name des Unternehmens oder der Firma
- **Steuernummer / USt-IdNr.** — Geschäftliche Steuernummer oder USt-IdNr.
- **Geschäftskunde** — Aktivieren Sie diese Option, um das Konto als B2B zu klassifizieren

Diese Felder helfen Ihnen, Großhandels- und Geschäftskunden getrennt von Einzelhandelskunden zu verwalten.

### Dashboard-Einstellungen

Wie der Kunde sein Account-Dashboard angepasst hat:
- **Dashboard-Layout** — Raster-, Listen- oder Kompaktansicht
- **Bestellverlauf anzeigen** — Ob der Bestellverlauf im Dashboard angezeigt wird
- **Wunschliste anzeigen** — Ob die Wunschliste im Dashboard angezeigt wird
- **Zuletzt angesehen Produkte anzeigen** — Ob kürzlich angesehene Produkte angezeigt werden
- **Empfehlungen anzeigen** — Ob Produktempfehlungen angezeigt werden

### Kommunikationspräferenzen

Opt-in-Status des Kunden für verschiedene Kommunikationstypen:
- **Newsletter abonniert** — Hat sich für allgemeine Newsletter angemeldet
- **Marketing-E-Mails** — Hat sich für Werbe-E-Mails angemeldet
- **Bestellbenachrichtigungen** — Hat sich für Bestellstatus-Updates angemeldet

### Kundenanalysen

Nur noch Lesen-Zusammenfassungen zu Kundenverhalten und -wert:
- **Kundenanalyse-Zusammenfassung** — RFM-Scores, Segment, Lebenszeitwert
- **Kaufverhalten-Zusammenfassung** — Bestellhäufigkeit, Durchschnittsbestellwert, bevorzugte Kategorien
- **Engagement-Zusammenfassung** — Letzter Login, E-Mail-Öffnungsraten, Seitenaktivität

Diese Analysenfelder werden automatisch berechnet und können nicht manuell bearbeitet werden. Siehe [Kundenanalyse verstehen](customer-analytics.md) für Details.

## Kundenkonto erstellen

Händler können manuell Kundenkonten für Telefonbestellungen, Abholungen vor Ort oder zur Vorregistrierung von Großhandelskunden erstellen.

1. Auf **+ Kundenprofil hinzufügen** in der oberen rechten Ecke klicken
2. Die erforderlichen und optionalen Felder ausfüllen:

| Feld | Erforderlich | Beschreibung |
|-------|----------|-------------|
| **Benutzer** | Ja | Wählen Sie ein vorhandenes Benutzerkonto aus oder erstellen Sie ein neues |
| **Telefon** | Nein | Telefonnummer des Kunden |
| **Geburtsdatum** | Nein | Für Altersverifikation und Geburtstagskampagnen |
| **Firmenname** | Nein | Geschäftsnamen für B2B-Kunden |
| **Steuer-ID / Umsatzsteuer-Nummer** | Nein | Geschäftliche Steueridentifikationsnummer |
| **Geschäftskunde** | Nein | Kästchen setzen, um als B2B-Konto zu kennzeichnen |

### Neuer Benutzer beim Hinzufügen eines Profils erstellen

Wenn der Kunde noch kein Benutzerkonto hat:
1. Auf das **+**-Symbol neben dem Benutzerfeld klicken
2. Die E-Mail-Adresse des Kunden eingeben (dies wird ihr Benutzername)
3. Optionale Eingabe von **Vornamen** und **Nachnamen**
4. Optionale Eingabe eines **Passworts**
5. **Passwort-Reset-E-Mail senden** markieren, falls kein Passwort gesetzt wurde
6. Das Benutzerkonto speichern
7. Die Felder des Kundenprofils vervollständigen
8. **Speichern** klicken

### Willkommensemails

Nach der Erstellung eines Kundenkontos:
- Wenn Sie ein Passwort gesetzt haben, kann der Kunde sich sofort mit diesem Passwort einloggen
- Wenn Sie kein Passwort gesetzt haben, sendet das System eine E-Mail zur Passwortwiederherstellung, damit der Kunde sein eigenes Passwort festlegen kann
- Sie können eine Willkommensemail manuell über das E-Mail-System unter **Marketing > E-Mail-Kampagnen** auslösen

## Kundeninformationen bearbeiten

Um Kundeninformationen zu aktualisieren:
1. Navigieren Sie zu **Kunden > Alle Kunden**
2. Klicken Sie auf den Namen des Kunden
3. Ändern Sie die Felder, die Sie aktualisieren möchten
4. **Speichern** klicken

### Was Sie bearbeiten können

**Kontaktdaten:**
- Name (über das Benutzerkonto)
- E-Mail-Adresse (über das Benutzerkonto)
- Telefonnummer
- Geburtsdatum

**B2B-Informationen:**
- Firmenname
- Steuer-ID / Umsatzsteuer-Nummer
- Kennzeichnung als Geschäftskunde

**Voreinstellungen:**
- Dashboard-Layout und Sichtbarkeitsvorgaben

### Was Sie nicht bearbeiten können

Diese Felder werden automatisch basierend auf dem Kundenverhalten berechnet:
- Gesamtausgaben / Kundewert
- Anzahl der Bestellungen
- Kundensegment (Champion, Treuer Kunde, Risikokunde, usw.)
- RFM-Scores
- Lebenszeitwert-Vorhersagen
- Letzte Bestelldatum
- Analyse-Zusammenfassungen

Wenn diese Felder falsch erscheinen, prüfen Sie die zugrunde liegenden Bestelldaten oder lösen Sie manuell eine Neuberechnung unter **Kunden > Analyse** → **Metriken neu berechnen** aus.

## Kundennotizen

Fügen Sie interne Notizen zu Kunden hinzu, um Supportanliegen, VIP-Wünsche oder Nachverfolgungsaufgaben zu verfolgen.

### Eine Notiz hinzufügen

1. Öffnen Sie ein Kundenprofil
2. Scrollen Sie zum **Kundennotizen**-Abschnitt (kann ein separater Reiter sein)
3. Auf **+ Notiz hinzufügen** klicken
4. Geben Sie die Notizdetails ein:

| Feld | Beschreibung |
|-------|-------------|
| **Notiztyp** | Allgemein, Supportanliegen, Beschwerde, Lob, VIP-Dienst, Nachverfolgung erforderlich, Zahlungsproblem, Versandproblem |
| **Titel** | Kurze Zusammenfassung der Notiz |
| **Inhalt** | Detaillierter Notizinhalt |
| **Nachverfolgung erforderlich** | Kästchen setzen, falls Aktion erforderlich ist |
| **Nachverfolgungsdatum** | Datum, bis zu dem nachverfolgt werden soll |
| **Abgeschlossen** | Kästchen setzen, wenn die Nachverfolgung abgeschlossen ist |

### Notiztypen

Bleiben Sie alle Markdown-Formatierungen, Bildpfade, Codeblöcke und technischen Begriffe erhalten.

| Typ | Verwendungszweck |
|------|----------|
| **Allgemeine Notiz** | Jede allgemeine Beobachtung zum Kunden |
| **Supportproblem** | Aufzeichnung eines Support-Tickets oder Problems |
| **Beschwerde** | Kundenbeschwerde zur Verfolgung und Lösung |
| **Lob** | Positives Feedback zum Kunden oder dessen Feedback über Sie |
| **VIP-Service** | Sonderbehandlungsanfragen für VIP-Kunden |
| **Nachverfolgung erforderlich** | Aufgaben, die bis zu einem bestimmten Datum erledigt werden müssen |
| **Zahlungsproblem** | Notizen zu Zahlungsproblemen oder Streitigkeiten |
| **Versandproblem** | Notizen zu Versandproblemen oder besonderen Lieferanfragen |

### Anzeigen des Notizverlaufs

Alle Notizen werden in chronologischer Reihenfolge im Kundenprofil angezeigt. Jede Notiz zeigt:
- Erstellungsdatum und -zeit
- Ersteller (Name des Mitarbeiters)
- Notiztyp-Badge
- Titel und Inhalt
- Nachverfolgungsstatus, falls zutreffend

### Interne vs. kunden sichtbare Notizen

Alle Kundennotizen sind standardmäßig **nur intern** — Kunden sehen diese Notizen nie. Sie dienen ausschließlich der Kommunikation im Händler-Team.

Wenn Sie sich mit dem Kunden in Verbindung setzen müssen, verwenden Sie das E-Mail-System unter **Marketing > E-Mail-Kampagnen** oder fügen Sie eine Bestellkommentar zur jeweiligen Bestellung hinzu.

## Umwandeln von Gast in registrierten Kunden

Gastkunden werden automatisch erstellt, wenn jemand den Checkout abschließt, ohne ein Konto zu erstellen. Ihr Benutzername folgt dem Muster `guest_10374`, wobei die Zahl eine eindeutige ID ist.

Um einen Gast in einen registrierten Kunden umzuwandeln:

1. Navigieren Sie zu **Kunden > Alle Kunden**
2. Suchen Sie den Gast über seine Bestell-E-Mail-Adresse
3. Klicken Sie auf das Gastkundenprofil
4. Klicken Sie auf den Link **Benutzer**, um das zugrunde liegende Benutzerkonto zu bearbeiten
5. Ändern Sie den **Benutzernamen** von `guest_10374` zur echten E-Mail-Adresse des Kunden
6. Ändern Sie die **E-Mail-Adresse** entsprechend
7. Fügen Sie optional **Vorname** und **Nachname** hinzu
8. Aktivieren Sie **Passwort-Reset-E-Mail senden**, damit der Kunde ein Passwort festlegen kann
9. Klicken Sie auf **Speichern**

Der Kunde kann sich nun mit seiner E-Mail-Adresse anmelden und sieht seine früheren Gastbestellungen in seinem Bestellverlauf.

### Warum Gastkunden umwandeln?

- Gastbestellungen werden nicht in Kundenanalysen oder Segmenten berücksichtigt
- Gäste können Bestellungen nicht verfolgen oder auf den Bestellverlauf zugreifen
- Die Umwandlung von Gästen erhöht die Anzahl der registrierten Kunden und verbessert die Genauigkeit der Analysen
- Registrierte Kunden sind eher bereit, wiederholt zu kaufen

## Deaktivieren vs. Löschen von Konten

### Deaktivieren eines Kundenkontos

Die Deaktivierung verhindert die Anmeldung, während alle Daten erhalten bleiben:

1. Öffnen Sie das Kundenprofil
2. Klicken Sie auf den Link **Benutzer**, um das Benutzerkonto zu bearbeiten
3. **Deaktivieren Sie "Aktiv"**
4. Klicken Sie auf **Speichern**

**Was passiert:**
- Der Kunde kann sich nicht anmelden
- Der Bestellverlauf wird erhalten
- Der Kunde kann später reaktiviert werden, indem "Aktiv" erneut aktiviert wird
- Analysen und Metriken bleiben intakt

**Verwenden Sie die Deaktivierung für:**
- Temporäres Suspendieren von Konten aufgrund von Zahlungsstreitigkeiten
- Blockieren von missbräuchlichen Kunden
- Kunden, die angefordert haben, keinen Zugang mehr zu erhalten, aber keine Datenlöschung wünschen

### Löschen eines Kundenkontos

Das Löschen entfernt das Konto und kann den Bestellverlauf verwaist lassen:

1. Öffnen Sie das Kundenprofil
2. Scrollen Sie nach unten und klicken Sie auf **Löschen**
3. Bestätigen Sie die Löschung

**Was passiert:**
- Das Kundenkonto wird dauerhaft entfernt
- Das Kundenprofil wird gelöscht
- Der Bestellverlauf kann verwaist sein (Bestellungen existieren, sind aber nicht mit einem Kunden verknüpft)
- Kann nicht rückgängig gemacht werden

**Verwenden Sie die Löschung für:**
- GDPR/CCPA-Datenlöschungsanfragen (Daten zuerst exportieren)
- Testkonten, die nie hätten existieren sollen
- Doppelte Konten, die versehentlich erstellt wurden

### GDPR-Konformität

Bevor Sie ein Kundenkonto im Rahmen einer GDPR-Anfrage löschen:

1. Navigieren Sie zu **Kunden > Alle Kunden**
2. Wählen Sie den Kunden aus
3. Verwenden Sie die Aktion **Daten exportieren**, um einen vollständigen Datenexport zu erstellen
4. Senden Sie den Export an den Kunden, wenn er dies angefordert hat
5. Fahren Sie dann mit der Löschung fort

Der Export umfasst: Kundenprofil, Bestellverlauf, Adressen, Notizen und Analysedaten.

## Tipps

- **Filter verwenden, um hochwertige Kunden zu identifizieren** — Filtern Sie nach Kundeneinzelwert, um Ihre Meister und VIPs zu finden
- **Prüfen Sie Kundennotizen regelmäßig** — Prüfen Sie mindestens wöchentlich offene Nachverfolgungsaufgaben
- **Berechnen Sie Analysen nicht manuell** — Lassen Sie das System RFM-Werte und Segmente automatisch berechnen
- **Wandeln Sie Gäste proaktiv in registrierte Kunden um** — Nachdem ein Gast einen zweiten Kauf getätigt hat, kontaktieren Sie ihn und bieten Sie an, ein ordnungsgemäßes Konto zu erstellen
- **Deaktivieren Sie stattdessen löschen** — Die Deaktivierung bewahrt die Daten und kann bei Bedarf rückgängig gemacht werden
- **Notizen während Supportanrufe hinzufügen** — Dokumentieren Sie Supportinteraktionen, damit andere Teammitglieder Kontext haben
- **Legen Sie Nachverfolgungsdaten fest** — Verwenden Sie das System für Nachverfolgungsaufgaben in Notizen, um zu vermeiden, dass etwas dem System entgeht
- **Respektieren Sie Kommunikationsvorlieben** — Senden Sie niemals Marketing-E-Mails an Kunden, die sich ausgemustert haben