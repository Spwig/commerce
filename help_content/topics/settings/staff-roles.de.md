---
title: Mitarbeiterrollen und Berechtigungen
---

Mitarbeiterrollen ermöglichen es Ihnen, genau zu steuern, was jedes Teammitglied sehen und tun kann – sowohl im Admin-Panel als auch am POS-Terminal. Definieren Sie Rollen mit spezifischen Berechtigungen und weisen Sie sie anschließend Mitarbeitern zu. Ein Benutzer kann mehrere Rollen innehaben, und seine effektiven Berechtigungen sind die Kombination aller zugewiesenen Rollen.

![Mitarbeiterrollen](/static/core/admin/img/help/staff-roles/role-list.webp)

## Funktionsweise

1. Sie erstellen **Rollen**, die einen Satz von Berechtigungen definieren (z. B. "Bestellmanager", "Kassierer")
2. Jede Rolle steuert zwei Arten von Zugriff: **Admin-Panel-Berechtigungen** und **POS-Berechtigungen**.
3. Sie **weisen Rollen** Mitarbeitern von deren Profilseite zu.
4. Die effektiven Berechtigungen eines Mitarbeiters sind die **Vereinigung** aller seiner Rollen – wenn eine Rolle Zugriff gewährt, hat der Benutzer diesen.
5. Berechtigungen werden aus Leistungsgründen **gecacht** und automatisch aktualisiert, wenn sich Rollen ändern.

## Vordefinierte Rollen

Spwig enthält 7 integrierte Rollen, die die häufigsten Teamstrukturen abdecken. Diese können nicht gelöscht werden, aber Sie können benutzerdefinierte Rollen für spezifischere Anforderungen erstellen.

| Rolle | Zugriff | Beschreibung |
|------|--------|-------------|
| **Store Owner** | Admin + POS | Vollzugriff auf alles. Für den primären Store-Administrator. |
| **Store Manager** | Admin + POS | Tagesgeschäft – Vollzugriff auf Produkte, Bestellungen, Kunden, Marketing und Suche. Nur-Lese-Zugriff auf Design, E-Mail, Zahlungen und Einstellungen. |
| **Content Editor** | Admin | Verwaltet Seiten, Blog-Beiträge, Design und Medien. Nur-Lese-Zugriff auf Produkte. |
| **Order Manager** | Admin | Bearbeitet Bestellungen, Versand, Retouren und Kundenservice. Nur-Lese-Zugriff auf Produkte. |
| **Marketing Manager** | Admin | Verwaltet Promotionen, Gutscheine, Affiliate-, Loyalitäts- und Empfehlungsprogramme. Nur-Lese-Zugriff auf Produkte, Kunden und Medien. |
| **Cashier** | Nur POS | Frontline-POS-Personal. Kann Verkäufe abwickeln und Geschenkkarten-Salden prüfen. Keine Rabatte, Erstattungen oder Bargeldverwaltung. |
| **Senior Cashier** | Nur POS | Erfahrenes POS-Personal. Kann Erstattungen abwickeln, Rabatte anwenden (bis zu 25 %), Bargeld verwalten und Schichten abschließen. |

## Erstellen einer benutzerdefinierten Rolle

Navigieren Sie zu **Einstellungen > Mitarbeiterrollen** und klicken Sie auf **Rolle hinzufügen**.

### Allgemeine Einstellungen

| Einstellung | Beschreibung |
|---------|-------------|
| **Anzeigename** | Der Rollename, der im Admin-Panel angezeigt wird (z. B. "Lagerpersonal") |
| **Beschreibung** | Eine kurze Erklärung, wofür diese Rolle gedacht ist |
| **Sortierreihenfolge** | Steuert die Anzeigereihenfolge in der Rollenliste |
| **Symbol** | Wählen Sie aus 20 Symbolen, um die Rolle visuell zu identifizieren |
| **Badge-Farbe** | Farbe, die für Rollen-Badges verwendet wird (Blau, Grün, Orange, Rot, Türkis, Grau) |
| **Admin-Panel** | Schalten Sie ein, ob diese Rolle Admin-Backend-Zugriff gewährt |
| **POS-Terminals** | Schalten Sie ein, ob diese Rolle POS-Terminal-Zugriff gewährt |

### Admin-Berechtigungskategorien

Der Tab für Admin-Berechtigungen gliedert alle Plattformfunktionen in 13 Kategorien. Für jede Kategorie legen Sie eines von drei Zugriffsstufen fest:

- **Keine** – Kein Zugriff auf diesen Bereich (Menüpunkte werden ausgeblendet)
- **Ansehen** – Nur-Lese-Zugriff (Daten können angesehen, aber nicht geändert werden)
- **Vollständig** – Vollzugriff (kann ansehen, erstellen, bearbeiten und löschen)

![Berechtigungskategorien](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Kategorie | Was wird gesteuert |
|----------|-----------------|
| **Produktkatalog** | Produkte, Kategorien, Marken, Attribute, Bestand, Lager, digitale Assets |
| **Bestellungen & Abwicklung** | Bestellungen, Erstattungen, Retouren, Versand, Versandkonfiguration |
| **Kunden** | Kundenprofile, Segmente, Analysen |
| **Inhalte & Seiten** | Seiten, Blogbeiträge, Ankündigungen, Formulare |
| **Design & Theme** | Themes, Header/Footer-Vorlagen, Menüs, Design-Tokens, benutzerdefiniertes CSS |
| **Marketing & Aktionen** | Aktionen, Gutscheine, Affiliate, Treueprogramme, Empfehlungen, Produkt-Feeds |
| **Mediathek** | Bilder, Videos, Ordner, Tags |
| **E-Mail-System** | E-Mail-Konten, Vorlagen, Zustellwarteschlange |
| **Zahlungen & Abrechnung** | Zahlungsanbieter, Transaktionen, Webhooks, Abonnements, Wechselkurse |
| **Suche** | Sucheinstellungen, Synonyme, Weiterleitungen, Analysen |
| **Shop-Einstellungen** | Seiteneinstellungen, Geolokalisierung, Länderzuordnungen, Geschäftsregeln |
| **POS-Verwaltung** | POS-Terminals, Schichten, Bargeldbewegungen, Belegvorlagen |
| **Benutzer & Rollen** | Mitarbeiterkonten, Rollen, API-Tokens |

Wenn ein Benutzer mehrere Rollen hat, gilt das **höchste** Zugriffslevel. Zum Beispiel: Wenn Rolle A für Produkte "Ansehen" und Rolle B "Vollzugriff" gewährt, erhält der Benutzer "Vollzugriff".

### POS-Berechtigungsschalter

Wenn die Rolle POS-Zugriff gewährt, können Sie im Tab POS-Berechtigungen genau festlegen, was ein POS-Bedienungsmitarbeiter tun darf. Diese Berechtigungen sind von den Admin-Berechtigungen getrennt und werden am POS-Terminal geprüft.

![POS-Berechtigungen](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Gruppe | Berechtigung | Beschreibung |
|-------|-----------|-------------|
| **Allgemein** | POS-Zugriff | Kann das POS-System überhaupt verwenden |
| **Verkäufe & Rabatte** | Manuelle Rabatte | Kann manuelle Rabatte auf Zeilen- oder Warenkorb-Ebene anwenden |
| | Maximale Rabatt-% | Der höchstens erlaubte Rabattprozentsatz (0–100) |
| | Preisüberschreibung | Kann Produktpreise an der Kasse überschreiben |
| **Erstattungen & Stornierungen** | Erstattungen bearbeiten | Kann Erstattungen für POS-Bestellungen bearbeiten |
| | Bestellungen stornieren | Kann POS-Bestellungen aus der aktuellen Schicht stornieren |
| **Geschenkkarten** | Geschenkkarten ausstellen | Kann neue Geschenkkarten an der Kasse ausstellen |
| | Geschenkkarten-Saldo prüfen | Kann Geschenkkarten-Salden abfragen |
| **Bargeldverwaltung** | Bargeldverwaltung | Kann Bargeldeinzahlungen und -auszahlungen durchführen |
| | Kasse öffnen | Kann die Kasse ohne Verkauf öffnen |
| | Schichten schließen | Kann Schichten schließen und eine Bargeldabrechnung durchführen |
| **Berichte** | POS-Berichte anzeigen | Kann Schichtberichte und Umsatzübersichten anzeigen |
| **Bestand** | Bestandsanpassungen | Kann Bestandsmengen anpassen (Wareneingang, Schaden, Nachzählung, Retoure) |

Für boolesche Berechtigungen gilt: Wenn **eine** der Rollen eines Benutzers sie aktiviert, hat der Benutzer diese Berechtigung. Für die Maximale Rabatt-% gilt der **höchste** Wert über alle Rollen hinweg.

## Mitarbeiter verwalten

Navigieren Sie zu **Einstellungen > Mitarbeiterverwaltung**, um Ihr Team anzuzeigen und zu verwalten.

### Mitarbeiterliste

Die Mitarbeiterliste zeigt alle Benutzer mit Mitarbeiterzugriff. Für jedes Mitglied können Sie Folgendes sehen:
- **Name und E-Mail**
- **Zugewiesene Rollen** (dargestellt als farbige Badges)
- **Zugriffstyp** — Nur Admin, nur POS oder beides
- **2FA-Status** — Ob die Zwei-Faktor-Authentifizierung aktiviert ist
- **Aktiv/Inaktiv**-Status

Verwenden Sie die Filter, um nach Rolle, Zugriffstyp oder 2FA-Status zu filtern.

### Rollen zuweisen

1. Klicken Sie auf einen Mitarbeiter, um sein Profil zu öffnen
2. Im Abschnitt **Rollen** sehen Sie Karten für jede verfügbare Rolle
3. Klicken Sie auf den Schalter auf einer Rollenkarte, um sie zuzuweisen oder zu entfernen
4. Änderungen wirken sofort — kein Speichern-Button erforderlich
5. Die Zusammenfassung **Wirksame Berechtigungen** unten zeigt das kombinierte Ergebnis aller zugewiesenen Rollen

### Neuen Mitarbeiter hinzufügen

1. Navigieren Sie zu **Einstellungen > Mitarbeiterverwaltung** und klicken Sie auf **Mitarbeiter hinzufügen**
2. Geben Sie die E-Mail-Adresse, den Vornamen und den Nachnamen des Benutzers ein
3. Legen Sie ein temporäres Passwort fest
4. Weisen Sie eine oder mehrere Rollen zu
5. Der Benutzer kann sich nun mit den Zugriffsrechten anmelden, die seine Rollen bereitstellen

## Rollen klonen

Um eine neue Rolle auf Basis einer vorhandenen zu erstellen:

1.

Öffnen Sie die Rolle, die Sie kopieren möchten
2.

Klicken Sie am Ende der Seite auf **Rolle kopieren**
3.

Wird eine neue Rolle mit allen gleichen Berechtigungen erstellt
4.

Benennen Sie sie um und passen Sie die Berechtigungen nach Bedarf an
5.

Speichern Sie die neue Rolle

Dies ist nützlich, wenn Sie eine Rolle benötigen, die einer vorhandenen Rolle ähnlich ist, aber geringfügige Unterschiede aufweist – beispielsweise einen „Junior-Manager“, der auf „Store Manager“ basiert, aber weniger Berechtigungen hat.

## Wie Berechtigungen angewandt werden

### Admin-Oberfläche

- **Menü-Sichtbarkeit** – Seitenbereiche werden für Kategorien ausgeblendet, bei denen der Benutzer „Keine“-Zugriff hat
- **Seitenzugriff** – Wenn versucht wird, eine eingeschränkte Seite zu besuchen, wird ein Berechtigungsfehler angezeigt
- **Aktionseinschränkungen** – Bei „Anzeige“-Zugriff werden Bearbeiten- und Löschen-Schaltflächen ausgeblendet und Speichervorgänge blockiert
- **Superuser-Überbrückung** – Superuser-Konten haben immer vollen Zugriff, unabhängig von Rollenzuweisungen
- **Eigentümer-only-Einstellungen** – Nur Superuser-Konten können diese verwenden, egal was eine Rolle erlaubt:
  - Domain- und SSL-Adressen (Ihre Webadresse und das Sicherheitszertifikat)
  - Datenbankbrowser, Abfrage-Runner, Backups und Backup-Ziele
  - Dateimanager und Systemprotokolle
  - Datenmigration und Store-Sync
  - Der Update-Server-Adressen
- **Eigentümer-Konten sind geschützt** – Mitarbeiter mit „Vollem“-Zugriff auf Benutzer und Rollen können andere Mitarbeiter verwalten und Rollen zuweisen, aber sie können keine Superuser-Konten bearbeiten oder jemanden zu einem Superuser machen
- **Medienbibliothek** – Jeder Mitarbeiter kann Bilder durchsuchen. Zum Hochladen ist „Volles“-Zugriff auf einen Bereich erforderlich, der Bilder verwendet, z. B. Katalog oder Inhalt. Bearbeiten oder Löschen von Bildern erfordert „Volles“-Zugriff auf Medien.
- **Einrichtungswizard** – Benötigt „Volles“-Zugriff auf Einstellungen. Mitarbeiter ohne diesen Zugriff sehen die Wizard-Banner oder Menüverknüpfung nicht.

### Rollen nur für Leute geben, denen Sie vollständig vertrauen

Einige Kategorien sind bei „Volle“-Zugriff mächtig, weil sie es jemandem ermöglichen, bestimmte Dinge zu tun:

- **Benutzer & Rollen** – Kann Rollen erstellen und sie jemandem zuweisen, einschließlich sich selbst, sodass sie auf jede andere Kategorie zugreifen können
- **Inhalt** und **Design** – Kann benutzerdefinierte HTML- und JavaScript-Codes zu Ihrem Storefront hinzufügen, die für jeden Besucher, einschließlich Sie, ausgeführt werden
- **System & Updates** – Kann Komponenten und Plattform-Updates installieren

Für alle anderen sollte die niedrigste Ebene vergeben werden, die es ihnen ermöglicht, ihre Arbeit zu erledigen.

## POS-Terminal

- **Login-Tor** – Nur Benutzer, die mindestens eine Rolle haben, bei der „POS-Terminals“ aktiviert sind, können sich am POS anmelden
- **Feature-Toggles** – POS-Tasten und Aktionen (Rückerstattung, Rabatt, Stornierung usw.) werden basierend auf den kombinierten POS-Berechtigungen des Benutzers angezeigt oder ausgeblendet
- **Rabatt-Obergrenze** – Der Maximalrabatt % setzt eine harte Grenze für den maximalen Rabatt fest, den ein POS-Bedienungskraft anwenden kann
- **API-Einhaltung** – Alle POS-Berechtigungen werden serverseitig in der API-Ebene geprüft, nicht nur in der Benutzeroberfläche

## Tipps

- **Starten Sie mit vordefinierten Rollen** – Die 7 eingebauten Rollen decken die meisten Teamstrukturen ab. Erstellen Sie nur dann benutzerdefinierte Rollen, wenn Sie genauere Zugriffssteuerungen benötigen.
- **Verwenden Sie das Klon-Feature** – Wenn Sie eine Rolle benötigen, die einer vorhandenen Rolle ähnelt, klonen Sie sie und passen Sie sie an, anstatt von Grund auf zu beginnen.
- **Weisen Sie bei Bedarf mehrere Rollen zu** – Ein Mitarbeiter, der mit Bestellungen und Marketing befasst ist, kann die Rollen „Bestellmanager“ und „Marketingmanager“ erhalten. Die Berechtigungen werden automatisch kombiniert.
- **Trennen Sie Admin- und POS-Zugriff** – Kassierer benötigen in der Regel keinen Admin-Zugriff, und Büroangestellte benötigen keinen POS-Zugriff. Verwenden Sie die Zugriffsschalter, um Dinge sauber zu halten.
- **Legen Sie Rabattbegrenzungen für POS-Bedienungskräfte fest** – Der Maximalrabatt % verhindert, dass Kassierer zu große Rabatte anwenden. Legen Sie ihn auf 0 fest, um keine Rabatte zu ermöglichen, oder eine vernünftige Obergrenze wie 10–25 % für Senior-Mitarbeiter.
- **Überprüfen Sie Rollen periodisch** – Wenn sich Ihr Team vergrößert, auditieren Sie Rollenzuweisungen, um sicherzustellen, dass Mitarbeiter den minimalen Zugriff für ihre Arbeit haben. Entfernen Sie Rollen, wenn sich die Positionen ändern.
- **Aktivieren Sie 2FA für sensible Rollen** – Mitarbeiter mit Zugriff auf Zahlungen, Einstellungen oder Benutzer-Management sollten zwei-Faktor-Authentifizierung aktiviert haben, um Sicherheit zu gewährleisten.