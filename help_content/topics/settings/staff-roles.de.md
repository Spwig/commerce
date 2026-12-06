---
title: Mitarbeiterrollen und Berechtigungen
---

Mitarbeiterrollen ermöglichen es Ihnen, genau zu steuern, was jeder Teammitglied im Admin-Bereich und am POS-Terminal sehen und tun kann. Definieren Sie Rollen mit spezifischen Berechtigungen und weisen Sie diese den Mitarbeitern zu. Ein Benutzer kann mehrere Rollen haben, und seine effektiven Berechtigungen sind die Kombination aller zugewiesenen Rollen.

![Mitarbeiterrollen](/static/core/admin/img/help/staff-roles/role-list.webp)

## So funktioniert es

1. Sie erstellen **Rollen**, die einen Satz von Berechtigungen definieren (z. B. "Bestellmanager", "Kassierer")
2. Jede Rolle kontrolliert zwei Arten von Zugriff: **Admin-Bereich-Berechtigungen** und **POS-Berechtigungen**
3. Sie **weisen Rollen** den Mitarbeitern aus deren Profilseite zu
4. Die effektiven Berechtigungen eines Mitarbeiters sind die **Vereinigung** aller Rollen – wenn eine Rolle Zugriff gewährt, hat der Benutzer ihn
5. Berechtigungen werden **cache**-gehalten, um die Leistung zu verbessern und werden automatisch aktualisiert, wenn sich die Rollen ändern

## Vordefinierte Rollen

Spwig beinhaltet 7 eingebaute Rollen, die die häufigsten Teamstrukturen abdecken. Diese können nicht gelöscht werden, aber Sie können benutzerdefinierte Rollen für spezifischere Anforderungen erstellen.

| Rolle | Zugriff | Beschreibung |
|------|--------|-------------|
| **Geschäftsinhaber** | Admin + POS | Vollzugriff auf alles. Für den primären Geschäftsinhaber. |
| **Geschäftsführer** | Admin + POS | Tägliche Operationen – Vollzugriff auf Produkte, Bestellungen, Kunden, Marketing und Suche. Nur zum Anschauen für Design, E-Mail, Zahlungen und Einstellungen. |
| **Inhaltseditor** | Admin | Verwaltet Seiten, Blog-Beiträge, Design und Medien. Nur zum Anschauen für Produkte. |
| **Bestellmanager** | Admin | Handhabt Bestellungen, Versand, Rückgaben und Kundenservice. Nur zum Anschauen für Produkte. |
| **Marketing-Manager** | Admin | Verwaltet Promotion, Gutscheine, Affiliate, Treueprogramme und Empfehlungsprogramme. Nur zum Anschauen für Produkte, Kunden und Medien. |
| **Kassierer** | Nur POS | Frontline-POS-Mitarbeiter. Kann Verkäufe abwickeln und den Gesamtwert von Geschenkgutscheinen prüfen. Keine Rabatte, Rückgaben oder Bargeldverwaltung. |
| **Senior-Kassierer** | Nur POS | Erfahrene POS-Mitarbeiter. Kann Rückgaben abwickeln, Rabatte (bis zu 25 %) anwenden, Bargeld verwalten und Schichten beenden. |

## Erstellen einer benutzerdefinierten Rolle

Gehen Sie zu **Einstellungen > Mitarbeiterrollen** und klicken Sie auf **Rolle hinzufügen**.

### Allgemeine Einstellungen

| Einstellung | Beschreibung |
|---------|-------------|
| **Anzeigename** | Der Rollenname, der im Admin-Bereich angezeigt wird (z. B. "Lagerpersonal") |
| **Beschreibung** | Eine kurze Erklärung, wofür diese Rolle gedacht ist |
| **Sortierreihenfolge** | Steuert die Anzeigereihenfolge in der Rollenliste |
| **Symbol** | Wählen Sie aus 20 Symbolen, um die Rolle visuell zu kennzeichnen |
| **Abzeichenfarbe** | Farbe für Rollenabzeichen (Blau, Grün, Orange, Rot, Türkis, Grau) |
| **Admin-Bereich** | Schalten Sie ein, ob diese Rolle den Admin-Bereichs-Zugriff gewährt |
| **POS-Terminals** | Schalten Sie ein, ob diese Rolle den POS-Terminal-Zugriff gewährt |

### Admin-Berechtigungskategorien

Der Admin-Berechtigungsreiter organisiert alle Plattformfunktionen in 13 Kategorien. Für jede Kategorie legen Sie einen von drei Zugriffsstufen fest:

- **Keine** – Kein Zugriff auf diesen Bereich (Menüpunkte werden ausgeblendet)
- **Anzeigen** – Nur-Lese-Zugriff (kann Daten ansehen, aber nicht ändern)
- **Voll** – Vollzugriff (kann ansehen, erstellen, bearbeiten und löschen)

![Berechtigungskategorien](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Kategorie | Steuerungsbereich |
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
| **Verkäufe & Rabatte** | Manuelle Rabatte | Kann manuelle Rabatte auf Zeilenebene oder auf den gesamten Warenkorb anwenden |
| | Maximale Rabatt-% | Der höchstens erlaubte Rabattprozentsatz (0–100) |
| | Preisüberschreibung | Kann Produktpreise an der Kasse überschreiben |
| **Erstattungen & Stornierungen** | Erstattungen bearbeiten | Kann Erstattungen für POS-Bestellungen bearbeiten |
| | Bestellungen stornieren | Kann POS-Bestellungen aus der aktuellen Schicht stornieren |
| **Geschenkkarten** | Geschenkkarten ausstellen | Kann neue Geschenkkarten an der Kasse ausstellen |
| | Geschenkkarten-Saldo prüfen | Kann Geschenkkarten-Salden abfragen |
| **Bargeldverwaltung** | Bargeldverwaltung | Kann Bargeldeinzahlungen und Bargeldauszahlungen durchführen |
| | Kasse öffnen | Kann die Kasse ohne Verkauf öffnen |
| | Schichten schließen | Kann Schichten schließen und die Kassenabrechnung durchführen |
| **Berichte** | POS-Berichte anzeigen | Kann Schichtberichte und Umsatzübersichten anzeigen |
| **Bestand** | Bestandsanpassungen | Kann Bestandsmengen anpassen (Wareneingang, Schaden, Zählung, Retoure) |

Für boolesche Berechtigungen gilt: Wenn **eine** der Rollen des Benutzers sie aktiviert, hat der Benutzer diese Berechtigung. Für die Maximale Rabatt-% gilt der **höchste** Wert über alle Rollen hinweg.

## Mitarbeiter verwalten

Navigieren Sie zu **Einstellungen > Mitarbeiterverwaltung**, um Ihr Team anzuzeigen und zu verwalten.

### Mitarbeiterliste

Die Mitarbeiterliste zeigt alle Benutzer mit Mitarbeiterzugriff. Für jedes Mitglied können Sie Folgendes einsehen:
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
5. Der Benutzer kann sich nun mit dem Zugriff anmelden, den seine Rollen bereitstellen

## Rollen klonen

Um eine neue Rolle auf Basis einer vorhandenen zu erstellen:

1.

Öffnen Sie die Rolle, die Sie kopieren möchten
2.

Klicken Sie unten auf der Seite auf **Rolle klonen**
3.

Es wird eine neue Rolle mit denselben Berechtigungen erstellt
4.

Benennen Sie sie um und passen Sie die Berechtigungen bei Bedarf an
5.

Speichern Sie die neue Rolle

Dies ist nützlich, wenn Sie eine Rolle benötigen, die einer vorhandenen ähnelt, aber geringfügige Unterschiede aufweist – beispielsweise ein „Junior Manager“ auf Basis des „Store Managers“, jedoch mit weniger Berechtigungen.

## Wie Berechtigungen angewendet werden

### Admin-Bereich

- **Menüsichtbarkeit** — Seitleistenabschnitte werden für Kategorien ausgeblendet, für die der Benutzer keinen Zugriff („None“) hat
- **Seitenzugriff** — Der Versuch, eine eingeschränkte Seite zu besuchen, führt zu einer Berechtigungsfehlermeldung
- **Einschränkungen bei Aktionen** — Bei „View“-Zugriff werden die Schaltflächen für Bearbeiten und Löschen ausgeblendet und Speichervorgänge blockiert
- **Superuser-Bypass** — Superuser-Konten haben immer vollen Zugriff, unabhängig von Rollenzuweisungen
- **Nur für den Inhaber** — Domain & SSL (die Webadresse und das Sicherheitszertifikat Ihres Shops) können nur von Superuser-Konten verwaltet werden. Keine Rolle gewährt diesen Zugriff, unabhängig von deren Berechtigungsebenen.
- **Setup-Assistent** — Erfordert „Full“-Zugriff auf Einstellungen. Mitarbeiter ohne diesen Zugriff sehen weder den Assistenten-Banner noch den Menülink.

### POS-Terminal

- **Anmeldekontrolle** — Nur Benutzer mit mindestens einer Rolle, bei der „POS Terminals“ aktiviert ist, können sich am POS anmelden
- **Funktionsumschalter** — POS-Schaltflächen und Aktionen (Rückerstattung, Rabatt, Storno usw.) werden basierend auf den zusammengeführten POS-Berechtigungen des Benutzers angezeigt oder ausgeblendet
- **Rabattgrenze** — Das Maximum Discount % erzwingt eine harte Grenze für die Höhe des Rabatts, den ein POS-Bedienungsmitarbeiter anwenden kann
- **API-Durchsetzung** — Alle POS-Berechtigungen werden serverseitig auf der API-Ebene geprüft, nicht nur in der Benutzeroberfläche

## Tipps

- **Beginnen Sie mit vordefinierten Rollen** — Die 7 integrierten Rollen decken die meisten Teamstrukturen ab. Erstellen Sie benutzerdefinierte Rollen nur, wenn Sie spezifischere Zugriffskontrollen benötigen.
- **Nutzen Sie die Klon-Funktion** — Wenn Sie eine Rolle benötigen, die einer vorhandenen ähnelt, klonen Sie diese und passen Sie sie an, anstatt sie von Grund auf neu zu erstellen.
- **Weisen Sie bei Bedarf mehrere Rollen zu** — Ein Mitarbeiter, der sowohl Bestellungen als auch Marketing bearbeitet, kann sowohl die Rolle „Order Manager“ als auch „Marketing Manager“ zugewiesen bekommen. Berechtigungen werden automatisch kombiniert.
- **Trennen Sie Admin- und POS-Zugriff** — Kassierer benötigen in der Regel keinen Admin-Zugriff, und Büroangestellte keinen POS-Zugriff. Verwenden Sie die Zugriffsumschalter, um die Berechtigungen sauber zu halten.
- **Legen Sie Rabattgrenzen für POS-Mitarbeiter fest** — Das Maximum Discount % verhindert, dass Kassierer übermäßige Rabatte anwenden. Setzen Sie es auf 0 für keine Rabatte oder auf einen angemessenen Höchstwert wie 10–25 % für erfahrene Mitarbeiter.
- **Prüfen Sie Rollen regelmäßig** — Wenn Ihr Team wächst, prüfen Sie die Rollenzuweisungen, um sicherzustellen, dass Mitarbeiter nur über den minimalen Zugriff verfügen, den sie für ihre Arbeit benötigen. Entfernen Sie Rollen, wenn Personen ihre Position wechseln.
- **Aktivieren Sie 2FA für sensible Rollen** — Mitarbeiter mit Zugriff auf Zahlungen, Einstellungen oder Benutzerverwaltung sollten aus Sicherheitsgründen die Zwei-Faktor-Authentifizierung aktiviert haben.