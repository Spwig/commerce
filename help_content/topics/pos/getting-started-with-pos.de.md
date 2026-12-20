---
title: Einstieg in die Kasse
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS-Kontrollzentrum, wie es bei einer frischen Installation ohne registrierte Terminals aussieht
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Erster Schritt des Zahlungsanbieter-Wizards mit verfügbaren Anbieteroptionen
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Lagerliste mit einem Geschäftsort, bei dem der POS-Schalter aktiviert ist
  save-to: core/static/core/admin/img/help/pos/
-->

Spwig POS verwandelt jeden Tablet-PC oder Browser in eine vollständige Ladenkasse – verbunden mit Ihrem Produktkatalog, Lagerbestand und Bestellhistorie. Diese Checkliste führt Sie von einer frischen Installation bis zum ersten Verkauf. Jeder Schritt verweist auf ein eigenes Thema, falls Sie die vollständigen Details benötigen.

![POS-Kontrollzentrum](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Schritt 1: POS für einen Geschäftsort aktivieren

POS-Terminals sind mit einem physischen Geschäftsort verbunden. In Spwig sind Geschäftsorte Lager, die als Einzelhandelsgeschäfte markiert sind.

1. Navigieren Sie im Admin-Menü zu **Katalog > Lager**.
2. Öffnen Sie das Lager, das Sie als Geschäftsort verwenden möchten, oder erstellen Sie ein neues.
3. Aktivieren Sie den **Einzelhandelsschalter** und geben Sie einen **POS-Anzeigenamen** ein (z. B. "High Street Store"). Dieser Name erscheint auf Quittungen und dem Terminal-Selector.
4. Speichern Sie das Lager.

Wenn Sie mehrere Geschäfte haben oder sie für regionale Berichte gruppieren möchten, erstellen Sie zunächst eine **Geschäftsgroup** unter **POS > Geschäftsgroups**, und weisen Sie jedes Lager dieser Gruppe zu. Geschäftsgroups ermöglichen es Ihnen, eine gemeinsame Währung, Zeitzone und Quittungsvorlage festzulegen, die alle Standorte in der Gruppe erben.

## Schritt 2: Erstellen oder überprüfen Sie mindestens ein Mitarbeiterkonto mit POS-Zugriff

Ihre Mitarbeiter melden sich an der Kasse mit denselben Anmeldeinformationen wie für die Spwig-Administration. Jedes Mitarbeiterkonto mit **Aktiv**-Status und mindestens der `pos_admin`-Berechtigung kann auf die Kasse zugreifen.

Um Zugriff zu prüfen oder zu gewähren, gehen Sie zu **Einstellungen > Mitarbeiterverwaltung**, öffnen Sie das Mitarbeiterkonto und stellen Sie sicher, dass das entsprechende POS-Rolle zugewiesen ist. Es ist kein separates POS-Konto erforderlich.

> **Zwei-Faktor-Anmeldung an der Kasse:** Wenn ein Konto zwei-Faktor-Anmeldung verwendet, fragt die Kasse nach dem Code der Authentifierungs-App nach dem Passwort. Ein Wiederherstellungscodes funktioniert ebenfalls.

## Schritt 3: Registrieren Sie das erste POS-Terminal

Ein Terminal stellt einen einzelnen Register oder ein Gerät dar. Sie registrieren es in der Administration und paaren Sie ein physisches Gerät damit, indem Sie einen einzigartigen Paarungscode verwenden.

1. Navigieren Sie zu **POS > POS-Terminals** und klicken Sie auf **+ POS-Terminal hinzufügen**.
2. Geben Sie dem Terminal einen Namen (z. B. "Vorderer Register") und weisen Sie es dem Geschäftsort zu, den Sie in Schritt 1 aktiviert haben.
3. Speichern Sie das Terminal. Spwig generiert einen **8-stelligen Paarungscode** – Sie sehen ihn auf der Detailseite des Terminals.
4. Öffnen Sie auf dem Gerät, das Sie als Register verwenden möchten, einen Browser und gehen Sie zu `/pos/`.
5. Geben Sie den Paarungscode ein, wenn Sie dazu aufgefordert werden. Das Gerät ist jetzt mit diesem Terminal verknüpft.

Der Paarungscode ist eindeutig. Wenn Sie ein Gerät erneut paaren müssen, öffnen Sie das Terminal in der Administration und klicken Sie auf **Paarungscode erneuern**.

Für Hardware-Konfigurationsoptionen (Quittungsdrucker, Barcode-Scanner, Kassenschublade) siehe [POS-Terminal-Einrichtung](pos-terminal-setup).

## Schritt 4: Konfigurieren Sie einen Zahlungsanbieter

Der Zahlungsanbieter verbindet Ihre Kartenlesegeräte mit einem Zahlungsnetzwerk wie Stripe Terminal oder Square. Nutzen Sie den 5-Schritt-Setup-Wizard, um Ihre Anmeldeinformationen einzugeben.

1. Navigieren Sie zu **POS > Zahlungsanbieter** und klicken Sie auf **Anbieter konfigurieren**.
2. Der Wizard öffnet sich unter `/admin/pos/terminal-provider/wizard/step1/`.

![Zahlungsanbieter-Wizard](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Wählen Sie Ihren Anbieter (z. B. **Stripe Terminal**) und befolgen Sie die Anweisungen auf dem Bildschirm durch alle fünf Schritte: Anbieter auswählen → Einrichtungsanweisungen → Zugangsdaten eingeben → Verbindung testen → Standort konfigurieren.
4.

Ein grünes **Verbunden**-Badge bestätigt, dass die Integration aktiv ist.

Wenn Sie nur Bargeld und manuelle Karteneingabe benötigen, wählen Sie **Manuell** als Anbieter – es sind keine Zugangsdaten erforderlich.

Für detaillierte Zugangsdatenfelder für jeden unterstützten Anbieter siehe [Einrichtung des POS-Zahlungsanbieters](pos-payment-provider-setup).

## Schritt 5: Kartenterminal koppeln

Wenn ein Zahlungsanbieter verbunden ist, können Sie einen physischen Kartenterminal mit einem Ihrer Terminals über den 3-Schritte-Terminal-Assistenten koppeln.

1. Navigieren Sie zu **POS > Kartenterminals** und klicken Sie auf **Terminal hinzufügen**.
2. Der Terminal-Assistent startet unter `/admin/pos/reader/wizard/step1/`.
3. Wählen Sie Ihren Anbieter aus und entscheiden Sie sich dann für **Neues Gerät registrieren** (Code eingeben, der auf dem Bildschirm des Terminals angezeigt wird) oder **Vorhandene entdecken** (Spwig ruft Terminals ab, die bereits beim Anbieter registriert sind).
4. Im letzten Schritt weisen Sie den Terminal dem Terminal zu, das Sie in Schritt 3 erstellt haben.

Jedes Terminal unterstützt einen zugewiesenen Kartenterminal. Sie können Terminals jederzeit aus der Liste der Kartenterminals neu zuweisen.

## Schritt 6: Beleg gestalten (optional für den ersten Tag)

Spwig erstellt automatisch eine Standard-Belegvorlage. Sie können sofort mit dem Verkauf beginnen, ohne sie anzufassen – die Standardvorlage druckt Ihren Store-Namen, die Adresse, den detaillierten Verkauf, die Zahlungsmethode und einen Fußzeilen-Text „Vielen Dank für Ihren Einkauf!“ aus.

Wenn Sie bereit sind, zu personalisieren, gehen Sie zu **POS > Belegvorlagen**. Zu den Optionen gehören Ihr Logo, die Steuernummer, QR-Code-Promotion, Rückgaberecht und Papierbreite (58 mm oder 80 mm für Thermodrucker). Sie können separate Vorlagen pro Store oder pro Store-Gruppe erstellen.

## Schritt 7: Ersten Schicht öffnen

Schichten verfolgen, wer Verkäufe abgewickelt hat und wie viel Bargeld in der Kasse sein sollte. Kassierer öffnen und schließen Schichten direkt am POS.

1. Gehen Sie auf dem gekoppelten Gerät zu `/pos/` und melden Sie sich mit Ihren Mitarbeiter-Zugangsdaten an.
2. Wählen Sie das Terminal und den Store-Standort aus.
3. Spwig fordert Sie auf, den **Anfangsbestand zu zählen** – geben Sie den Bargeldbetrag ein, der sich bereits in der Kasse befindet (geben Sie `0` ein, wenn die Kasse leer ist).
4. Tippen Sie auf **Schicht öffnen**. Die Kasse ist nun bereit für den Verkauf.

Für eine vollständige Erklärung zu Schichten, Bargeldbewegungen und Abrechnungsberichten siehe [Verwaltung von POS-Schichten](pos-shifts).

## Schritt 8: Ersten Verkauf abwickeln

Sobald eine Schicht geöffnet ist, ist der Verkauf unkompliziert:

1. Suchen Sie Produkte nach Name, scannen Sie einen Barcode oder durchsuchen Sie Kategorien, um Artikel zum Warenkorb hinzuzufügen.
2. Wenden Sie bei Bedarf einen Rabatt oder einen Gutscheincode an.
3. Tippen Sie auf **Kassieren**, um die Zahlung zu beginnen. Wählen Sie die Zahlungsmethode (Bargeld, Karte über Terminal oder geteilte Zahlung).
4. Bei Kartenzahlungen fordert der Terminal den Kunden auf, seine Karte zu tippen oder einzulegen.
5. Der Beleg wird automatisch gedruckt (oder eine digitale Belegoption wird angezeigt). Die Bestellung wird in Echtzeit in Ihrem Bestellverlauf gespeichert.

## Schritt 9: Schicht am Ende des Tages schließen

Das Schließen einer Schicht sperrt die Kasse und erstellt eine Abrechnungszusammenfassung.

1. Tippen Sie im POS-Menü auf **Schicht schließen**.
2. Zählen Sie das Bargeld in der Kasse und geben Sie den Gesamtbetrag ein, wenn Sie dazu aufgefordert werden.
3. Spwig berechnet das erwartete Bargeld basierend auf dem Anfangsbestand, Bargeldverkäufen und allen Bargeldbewegungen während der Schicht und zeigt Ihnen die Differenz an.
4. Bestätigen Sie das Schließen. Der Schichtbericht wird gespeichert und ist in **POS > Schichten** in Ihrem Admin-Bereich sichtbar.

Erfassen Sie alle während des Tages aus der Kasse entnommenen oder hinzugefügten Bargeldbeträge als **Bargeldbewegungen** (über das Schichtmenü), anstatt den Abschlussbestand anzupassen – so bleibt Ihre Abrechnung genau.

## Tipps

- Führen Sie die Schritte 1 bis 5 vor Ihrem ersten Handelstag durch.

Schritte 6 bis 9 können am selben Tag durchgeführt werden.
- Verwenden Sie ein starkes, aber leicht zu merkendes Passwort für das Personal — da sich die Kassierer am Terminal ihre Anmeldedaten eingeben, verlangsamen zu komplexe Passwörter sie.
- Klicken Sie bei nicht online verfügbaren Kartenlesern auf **Sync readers** auf der Seite Kartenleser, um den neuesten Status von Ihrem Anbieter abzurufen.
- Testen Sie den gesamten Ablauf (Schicht öffnen → Verkauf → Kassenbeleg → Schicht schließen) mit einer Testtransaktion von 0,01 $ vor Ihrem geschäftigen Handelszeitraum.
- Der POS-Arbeitsplatz funktioniert offline für einfache Barverkäufe.

Kartenterminal-Zahlungen erfordern eine Internetverbindung, um autorisiert zu werden.
- Sie können mehrere Terminals an einem Geschäftsort haben — fügen Sie eine neue Terminal-Datei im Admin-Bereich hinzu und paaren Sie sie mit einem anderen Gerät.