---
title: Konfigurieren der Shop-Einstellungen
---

Shop-Einstellungen ist der zentrale Ort, an dem Sie die Identität, Lokalisierung, das Branding und die betrieblichen Einstellungen Ihres Shops konfigurieren. Navigieren Sie zu **Einstellungen > Shop-Einstellungen**, um zu beginnen.

![Allgemeiner Tab der Shop-Einstellungen](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Allgemeiner Tab

Der Tab **Allgemein** enthält die grundlegenden Identitätseinstellungen Ihres Shops.

### Shop-Identität

- **Shop-Name** — Der Anzeigename, der in Seitentiteln, E-Mails und der Admin-Kopfzeile angezeigt wird.
- **Slogan** — Eine kurze Beschreibung Ihres Shops, die für SEO und das Teilen in sozialen Medien verwendet wird.
- **Website-URL** — Die öffentliche Webadresse Ihres Shops. Diese wird in E-Mails, bei der Sitemap-Erstellung und beim Linkaufbau verwendet.
- **Headless-Storefront-URL** — Nur für Shops, deren Kunden auf einer separaten Website einkaufen, die über die Spwig-API verbunden ist. Geben Sie die Adresse dieser Website ein, z. B. `https://shop.example.com`. Wenn Kunden dort um ein Zurücksetzen des Passworts bitten, öffnet der Link in der E-Mail diese Website. Lassen Sie das Feld leer, wenn Kunden in Ihrer Spwig-Storefront einkaufen.

### Kontaktinformationen

- **Kontakt-E-Mail** — Empfängt Bestellbenachrichtigungen und wird in Kundenkommunikation angezeigt.
- **Telefonnummer** — Optionale Support-Telefonnummer, die im Footer und in E-Mails angezeigt wird.

### Geschäftsadresse

Geben Sie Ihre vollständige Adresse (Straße, Stadt, Bundesland, Postleitzahl, Land) ein. Diese wird verwendet für:
- Berechnung des Versandorts
- Steuerberechnungen
- Rechtliche Anforderungen und Rechnungen

## Branding

### Logo

Laden Sie Ihr Shop-Logo hoch (PNG oder SVG empfohlen, ca. 200x50px mit transparentem Hintergrund). Das Logo erscheint in:
- Der Kopfzeile der Storefront
- E-Mail-Vorlagen
- Dem Admin-Panel

### Favicon

Laden Sie ein quadratisches Favicon hoch (ICO oder PNG, 32x32px). Es erscheint als:
- Browser-Tab-Symbol
- Lesezeichen-Symbol
- Symbol auf dem mobilen Startbildschirm

## Lokalisierung

### Standardsprache

Wählen Sie die Primärsprache Ihres Shops aus 10 unterstützten Optionen:

| Sprache | Code |
|----------|------|
| Englisch | en |
| Spanisch | es |
| Französisch | fr |
| Deutsch | de |
| Portugiesisch | pt |
| Japanisch | ja |
| Chinesisch (vereinfacht) | zh-hans |
| Chinesisch (traditionell) | zh-hant |
| Russisch | ru |
| Arabisch | ar |

Die Standardsprache steuert die Sprache der Admin-Oberfläche und den Fallback für Storefront-Inhalte.

### Zeitzone

Wählen Sie die Zeitzone Ihres Shops für genaue Bestellzeitstempel, geplante Promotionen und Berichte.

### Währung

- **Standardwährung** — Die primäre Währung für Preisgestaltung und Buchhaltung.
- **Mehrwährung** — Aktivieren Sie diese Option, um Kunden die Anzeige von Preisen in ihrer bevorzugten Währung mit automatischer Umrechnung anhand aktueller Wechselkurse zu ermöglichen.

Konfigurieren Sie zusätzliche Währungen unter **Einstellungen > Shop-Einstellungen > Währung**.

## E-Commerce-Einstellungen

### Gastbestellung

Erlauben Sie Käufe ohne Erstellung eines Kontos:
- Schnellere Checkout-Abläufe
- Geringere Hürden für Erstbesteller
- Weniger Kundendaten werden erfasst

### Zeitpunkt der Kontoerstellung

Steuern Sie, wann Kunden zur Erstellung eines Kontos aufgefordert werden:

| Option | Beschreibung |
|--------|-------------|
| **Nach dem Kauf (Empfohlen)** | Aufforderung zur Kontoerstellung nach einer erfolgreichen Bestellung — nutzt die positive Stimmung nach dem Kauf für die beste Conversion |
| **Während des Checkouts** | Konto erstellen, bevor die Zahlung verarbeitet wird |
| **Vor dem Checkout** | Konto erforderlich, bevor eingekauft werden kann (nicht empfohlen — reduziert die Conversion) |

Sie können auch eine benutzerdefinierte **Kontoerstellungsnachricht** festlegen, um die Vorteile der Registrierung zu erklären.

### Lagerbestands-Standardwerte

- **Lagerbestand verfolgen** — Globale Bestandsverfolgung aktivieren
- **Schwellerwert für niedrigen Bestand** — Bestandsniveau, bei dem Warnungen über niedrigen Bestand an die Admin-E-Mail gesendet werden (Standard: 10 Einheiten)

### Lagerintelligenz

![Karte der Lagerintelligenz mit den Feldern Standard-Nachschubzeit, Sicherheitsbestandsfaktor, Berechnungszeitraum für die Absatzgeschwindigkeit, Nachbestellungen standardmäßig erlauben und Häufigkeit von Warnungen bei niedrigem Bestand](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Diese Einstellungen passen die automatischen Berechnungen für Nachschub, Sicherheitsbestand und Absatzgeschwindigkeit an und steuern, wie Situationen mit fehlendem oder niedrigem Bestand behandelt werden.

- **Standard-Nachschub-Lieferzeit (Tage)** — Wie viele Tage es in der Regel dauert, bis Nachschub von Ihrem Lieferanten eintrifft, nachdem Sie eine Bestellung aufgegeben haben (Standard: 14).

Die Prognosefunktion verwendet dies, um Produkte zu kennzeichnen, die *jetzt* nachbestellt werden müssen, um einen Lagerbestand von null zu vermeiden, bevor der neue Bestand eintrifft.
- **Sicherheitsbestand-Multiplikator** — Ein Puffer, der über die erwartete Nachfrage hinaus angewendet wird, um Verkaufsspitzen oder Lieferverzögerungen des Lieferanten abzufedern.

Zum Beispiel baut ein Multiplikator von `1,5` einen Puffer von 50 % über Ihrem berechneten Sicherheitsbestand ein; `2,0` verdoppelt ihn.

Erhöhen Sie diesen Wert für Produkte, bei denen ein Ausverkauf kostspielig ist (Bestseller, saisonale Artikel); senken Sie ihn für langsam verkaufte Ware, die Sie nicht überbestellen möchten.
- **Berechnungszeitraum für die Absatzgeschwindigkeit (Tage)** — Der Rückblick-Zeitraum, den Spwig verwendet, um die Absatzgeschwindigkeit jedes Produkts zu berechnen, was wiederum die Vorschläge für Nachbestellungen und die Werte für die verfügbaren Vorratstage steuert (Standard: 30).

Ein kürzerer Zeitraum reagiert schneller auf jüngste Nachfrageänderungen; ein längerer Zeitraum glättet saisonale Spitzen, damit eine einzelne geschäftige Woche die Prognose nicht verzerrt.
- **Rückbestellungen standardmäßig zulassen** — Die anfängliche Einstellung für Rückbestellungen, die auf neu erstellte Produkte angewendet wird (standardmäßig deaktiviert).

Jedes Produkt kann dies weiterhin individuell auf seiner eigenen Produktseite überschreiben, und bestehende Produkte behalten ihre bereits vorhandenen Einstellungen bei — die Änderung dieser Einstellung ändert nur den Standardwert, mit dem neue Produkte starten, und aktualisiert Ihren Katalog nicht rückwirkend.
- **Häufigkeit von Warnungen bei niedrigem Bestand** — Wie oft Ihre Spwig-App über niedrigen Bestand benachrichtigt wird: **Echtzeit** sendet eine Push-Benachrichtigung, sobald ein Produkt seinen Schwellenwert für niedrigen Bestand unterschreitet; **Tägliche Zusammenfassung** und **Wöchentliche Übersicht** senden stattdessen eine einzelne Push-Benachrichtigung, die alle aktuell lagerknappen Produkte in diesem Zeitplan zusammenfasst.

Diese Einstellung wird nur wirksam, wenn **Warnungen bei niedrigem Bestand** (E-Mail-Einstellungen, unten) aktiviert ist — bei deaktivierten Warnungen werden keine Benachrichtigungen in irgendeiner Häufigkeit gesendet.

### Dokumente & Rechnungsstellung

![Karte für Dokumente & Rechnungsstellung mit ausgefüllten Feldern für Steuernummer / USt-IdNr., Fußzeilentext für Rechnungen, Fußzeilentext für Lieferscheine und Logo-Breite für Dokumente mit Beispielen](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Diese Felder füllen die Rechnungen und Lieferscheine aus, die Spwig für Bestellungen erstellt — zum Beispiel, wenn ein Händler eine PDF-Rechnung herunterlädt oder per E-Mail versendet, oder einen Lieferschein für eine Sendung druckt.

- **Steuernummer / USt-IdNr.** — Ihre geschäftliche Steueridentifikationsnummer. Wird auf generierten Rechnungen gedruckt, damit diese den lokalen Anforderungen an die Steuerdokumentation entsprechen.
- **Fußzeilentext für Rechnungen** — Freier Text, der unten auf jeder generierten Rechnung angezeigt wird. Häufige Verwendungszwecke: Zahlungsbedingungen ("Zahlung innerhalb von 30 Tagen fällig"), eine Dankesnachricht oder Bankverbindungsdetails.
- **Fußzeilentext für Lieferscheine** — Freier Text, der unten auf jedem generierten Lieferschein angezeigt wird. Häufige Verwendungszwecke: Rücksendeanweisungen oder eine Notiz für das Lager-/Versandteam.
- **Logo-Breite für Dokumente (px)** — Die Breite Ihres Shop-Logos, wie es auf generierten PDF-Rechnungen und Lieferscheinen erscheint (Standard: 200px). Die Höhe skaliert automatisch entsprechend, sodass die Proportionen Ihres Logos erhalten bleiben. Das Logobild selbst stammt aus Ihrem **Logo** (Branding, oben) — SVG-Logos werden nicht auf PDF-Dokumenten gezeichnet, laden Sie also eine PNG- oder JPG-Version Ihres Logos hoch, wenn Sie Vektorgrafiken im Shop verwenden.

## E-Mail-Einstellungen

Konfigurieren Sie die E-Mail-Versand-Einstellungen unter **Einstellungen > E-Mail-Konten** und **Einstellungen > E-Mail-Vorlagen**. Weitere Details finden Sie unter [E-Mail-Konfiguration](/help/email-configuration).

Wichtige E-Mail-Einstellungen, die in den Shop-Einstellungen verfügbar sind:

- **Bestätigungs-E-Mails** — Automatische Bestätigungs-E-Mails ein- oder ausschalten
- **Versandbenachrichtigungs-E-Mails** — Versand-Update-Benachrichtigungen ein- oder ausschalten
- **Warnungen bei niedrigem Bestand** — Sendet Warnungen an die Admin-E-Mail-Adresse, wenn der Bestand unter den Schwellenwert fällt
- **E-Mail-Versandmodus** — Aktiv (normaler Versand), Pausiert (alle E-Mails zurückhalten) oder Nur protokollieren (aufzeichnen, aber nie senden)
- **Test-Umleitungse-Mail** — Leitet alle ausgehenden E-Mails an eine einzelne Adresse zur Testzwecken um

## Sicherheitseinstellungen

### Zwei-Faktor-Authentifizierung (2FA)

Steuern Sie, ob Mitarbeiter die Verwendung der Zwei-Faktor-Authentifizierung (2FA) verpflichtend nutzen müssen:

| Einstellung | Beschreibung |
|---------|-------------|
| **Optional** | Mitarbeiter können 2FA aktivieren, es ist jedoch nicht verpflichtend |
| **Empfohlen** | Mitarbeiter sehen einen Hinweis, der sie zur Einrichtung von 2FA ermutigt |
| **Verpflichtend** | Mitarbeiter können den Adminbereich nicht aufrufen, bis 2FA aktiviert ist |

- **Gnadenfrist (Tage)** — Wie viele Tage Mitarbeiter haben, um 2FA nach der Aktivierung der Pflicht einzurichten
- **Vertrauenswürdige Geräte zulassen** — Ermöglicht es Mitarbeitern, die 2FA-Verifizierung auf erkannten Geräten für eine festgelegte Anzahl von Tage zu überspringen

Sobald jemand 2FA auf seinem Konto aktiviert hat, reicht das Passwort allein nicht mehr zum Anmelden aus. Bis sie einen Code eingeben oder ein vertrauenswürdiges Gerät verwenden, bleiben sie überall abgemeldet, einschließlich im Storefront und in der mobilen App. Wenn jemand 2FA aktiviert, bleibt er im Browser, den er verwendet hat, angemeldet, und muss sich in anderen Browsern und in der mobilen App erneut mit einem Code anmelden.

Die Point of Sale (POS) ist die Ausnahme: Mitarbeiter melden sich an einem POS-Terminal nur mit ihrem Passwort an, und diese Anmeldung öffnet nur den POS, nicht den Adminbereich.

## Cookie-Einwilligung

Konfigurieren Sie die Cookie-Einwilligungsbanner, die Storefront-Besuchern angezeigt werden:

- **Cookie-Einwilligung aktiviert** — Zeigt oder blendet das Cookie-Banner aus
- **Banner-Position** — Wo das Banner auf dem Bildschirm angezeigt wird (untere Leiste, Eck-Popup usw.)
- **Einwilligungsmodus** — Einfache Benachrichtigung, Opt-in oder Opt-out
- **Banner-Titel und Text** — Anpassbarer Titel und Beschreibung, die Besuchern angezeigt werden
- **Kategorie-Beschreibungen** — Separate Beschreibungen für Analyse-, Marketing- und Funktions-Cookies

Alle Banner-Textfelder unterstützen Übersetzungen für mehrsprachige Stores.

## Kommunikation

Der Tab **Kommunikation** steuert, wie Ihr Store die Einwilligung für Marketing-E-Mails und SMS einholt, bestätigt und es Kunden ermöglicht, diese Einwilligung zu verwalten. Diese Einstellungen bestimmen Ihre rechtliche Compliance-Position (DSGVO für E-Mails, TCPA für SMS), daher sollten Sie sie vor dem Launch mit Ihrem eigenen Rechtsbeistand überprüfen — Spwig stellt die Steuerungselemente bereit, keine Rechtsberatung.

![Kommunikations-Tab mit Karten für E-Mail-Marketing-Einwilligung, Einstellungen & Abmeldung und SMS-Einwilligung](/static/core/admin/img/help/store-settings/communications-tab.webp)

### E-Mail-Marketing-Einwilligung

- **Doppelte Opt-in für Marketing-E-Mails aktivieren** — Wenn aktiviert, erhalten Kunden, die sich für Marketing-E-Mails anmelden, eine Bestätigungs-E-Mail und müssen auf den Link darin klicken, bevor Spwig ihnen eine Marketing-Nachricht sendet. Wenn deaktiviert, reicht das Haken setzen im Marketing-Opt-in-Feld allein aus. Standardmäßig aktiviert, im Einklang mit DSGVO-Best-Practice.
- **Standard-Marketing-Opt-in-Status** — Der anfängliche Marketing-Opt-in-Status, der neu erstellten Kundenkonten zugewiesen wird. Standardmäßig deaktiviert (DSGVO Opt-out), sodass neue Kunden von Marketing-E-Mails abgemeldet sind, bis sie sich aktiv anmelden.

Wenn die doppelte Opt-in aktiviert ist, löst die Anmeldung eine Bestätigungs-E-Mail mit einem Verifizierungslink aus. Bis der Kunde darauf klickt, wird er als angemeldet, aber nicht bestätigt erfasst, und Marketing-Versendungen überspringen ihn — transaktionale E-Mails (Bestellbestätigungen, Versandupdates, Passwort-Resets) werden von dieser Einstellung nie beeinflusst.

### Einstellungen & Abmeldung

- **Kundeneinstellungszentrum aktivieren** — Wenn aktiviert, können Kunden ihre E-Mail- und SMS-Einstellungen über eine Selbstbedienungsseite verwalten, die von ihrem Kontodashboard verlinkt ist. Wenn deaktiviert, geben diese Seite und ihre unterstützende API nicht verfügbar zurück und der Dashboard-Link wird ausgeblendet. Ein-Klick-Abmelde-Links in Ihren E-Mails funktionieren in beiden Fällen weiter — dieser Ausweg ist für die Compliance erforderlich und wird von diesem Schalter nicht beeinflusst.
- **Abmeldegründe erfassen** — Wenn aktiviert, fragt die Ein-Klick-Abmelde-Seite den Kunden vor der Bestätigung nach einem kurzen Grund: *Ich erhalte zu viele E-Mails*, *Der Inhalt ist nicht relevant für mich*, *Ich habe mich nie dafür angemeldet*, *Ich habe kein Interesse mehr* oder *Sonstiges*. Der von einem Kunden ausgewählte Grund wird im Einwilligungs-Audit-Trail aufgezeichnet, damit Sie Abmelde-Muster im Laufe der Zeit überprüfen können.

### SMS-Einwilligung

- **SMS-Prüfung erforderlich** — Wenn aktiviert (Standard), muss ein Kunde seine Handynummer mit einem einheitlichen Code vor dem Empfang von SMS durch Spwig verifizieren, einschließlich Werbetexte.

Wenn deaktiviert, ist das Abhaken des SMS-Opt-in-Feldes allein ausreichend, um den Versand zu starten.

Der Standardwert wurde aus Sicherheitsgründen für die TCPA auf **aktiv** geändert — deaktivieren Sie ihn nur, wenn Sie in Ihrem Anmeldeprozess einen anderen Verifizierungsschritt haben.

## Wartungsmodus

Aktivieren Sie den Wartungsmodus, um Ihren Shop vorübergehend offline zu schalten:
- Zeigt eine benutzerdefinierte Wartungsnachricht für Besucher an
- Sie können einen **Wartungsseiten**-Link erstellen, der im Page Builder gebaut wurde, um ein vollständig markenfremdes Wartungserlebnis zu bieten
- Begrenzt den Zugriff auf Admin-Benutzer
- Nützlich bei großen Updates oder Migrationen

## Soziale Medien

Verknüpfen Sie die sozialen Medien Ihres Ladens. Diese erscheinen im Footer und in E-Mail-Vorlagen:

- **Facebook-URL**
- **Twitter-URL**
- **Instagram-URL**
- **LinkedIn-URL**

## SEO-Standardwerte

Legen Sie Standard-Meta-Tags fest, die verwendet werden, wenn Seiten keine eigenen SEO-Einstellungen haben:

- **Meta-Titel** — Standardseitentitel (max. 60 Zeichen)
- **Meta-Beschreibung** — Standardbeschreibung, die in Suchergebnissen angezeigt wird (max. 160 Zeichen)
- **Meta-Schlüsselwörter** — Standard-komma-getrennte Schlüsselwörter

## Steuer-Einstellungen

Konfigurieren Sie die Steuererhebung unter **Einstellungen > Steuer-Einstellungen**:

1. **Berechnungsmethode** — Nach Versandadresse, Rechnungsadresse oder Geschäftsort
2. **Steuersätze** — Legen Sie Sätze nach Region und Produktsteuerklasse fest
3. **Steuerausgabe** — Zeigen Sie Preise mit Steuern, ohne Steuern oder beides an

## Tipps

- Richten Sie Ihre Zeitzone korrekt ein, bevor Sie Bestellungen verarbeiten — dies beeinflusst alle Zeitenstempel und Berichte.
- Aktivieren Sie den Gastkauf, um die Konversionsrate zu verbessern.
- Füllen Sie Ihre Geschäftadresse aus, um genaue Versand- und Steuerberechnungen zu gewährleisten.
- Laden Sie sowohl ein Logo als auch ein Favicon hoch, um ein professionelles, markenfremdes Erlebnis zu gewährleisten.
- Verwenden Sie das **Nach dem Kauf**-Kontoerstellungszeitpunkt für die beste Registrierungsrate.
- Aktivieren Sie die Durchsetzung der Zwei-Faktor-Authentifizierung für Mitarbeiter, um den Shop-Admin zu schützen.
- Testen Sie E-Mail-Flüsse mit der **Test-Weiterleitungs-E-Mail**-Einstellung, bevor Sie live gehen.
- Legen Sie die **Standard-Wiederbeschaffungs-Vorlaufzeit** so fest, dass sie Ihrem langsamsten regulären Lieferanten entspricht — die Wiederbeschaffungsprognose wendet diesen einzelnen Wert über Ihr gesamtes Katalogverzeichnis an, also achten Sie darauf, dass Sie bei Ihren langsamsten Produkten bleiben.
- Verkürzen Sie das **Geschwindigkeitsberechnungsfenster**, wenn Sie häufige Promotionen oder Neuzugänge durchführen und die Prognose schnell auf die letzten paar Tage des Verkaufs reagieren möchte; verlängern Sie es, um eine stabilere, weniger störende Sicht auf die Nachfrage zu erhalten.
- Wenn Sie **Standardmäßig Rückbestellungen zulassen**, beachten Sie, dass dies nur den Ausgangspunkt für Produkte darstellt, die *nach* der Änderung erstellt wurden — besuchen Sie bei Bedarf einzelne Produkte erneut, wenn Sie Rückbestellungen für Ihr aktuelles Katalogverzeichnis aktivieren möchten.
- Passen Sie die **Benachrichtigungshäufigkeit bei niedrigem Lagerbestand** an, wie aktiv Sie den Lagerbestand verwalten: **Echtzeit** für schnelle Kataloge, bei denen jede Lagerauslastungsgefahr sofort beachtet werden muss, **Täglicher Überblick** oder **Wöchentliche Zusammenfassung**, um bei einem größeren Katalog Alert-Fatigue zu vermeiden.
- Füllen Sie Ihre **Steuer-ID / Umsatzsteuer-Nummer** und Fußzeilentext vor dem ersten echten Rechnungsausgang an einen Kunden aus — beide Felder sind standardmäßig leer.
- Wenn Ihr **Logo** ein SVG ist, laden Sie auch eine PNG- oder JPG-Version hoch — die **Dokumenten-Breite des Logos** hat keinen Einfluss auf PDFs, da Spwig keine SVG-Kunstwerke auf generierten Rechnungen und Versandlisten zeichnen kann.
- Lassen Sie **Doppelter Opt-In für Werbe-E-Mails** aktiviert, es sei denn, Sie haben einen spezifischen Grund, es auszuschalten — es ist die sicherere Standardoption für die GDPR und schützt Ihre Absenderreputation, indem unverifizierte Adressen von Ihren Werbe-E-Mails ferngehalten werden.
- Lassen Sie **Standardmäßiger Werbe-Opt-In-Zustand** deaktiviert.

Das Vorauswählen der Marketing-Zustimmung für neue Konten untergräbt die GDPR-Opt-in-Pflicht, selbst wenn ein Kunde es technisch gesehen wieder abwählen könnte.
- Deaktivieren Sie **Kundenpräferenzzentrum aktivieren** nicht nur, um Ihr Kontodashboard zu vereinfachen – ohne diese Funktion können Kunden zwar weiterhin von einer einzelnen Nachrichtentyp abbestellen, verlieren aber die Möglichkeit, ihre Präfeenzen feinjustieren zu können (z. B. Versandupdates behalten, aber den Newsletter abbestellen).
- Lassen Sie **SMS-Verifizierung erforderlich** aktiviert, es sei denn, Ihr Registrierungsprozess bestätigt Telefonnummern auf andere Weise (z. B. eine SMS-basierte Anmeldung) – diese Einstellung existiert speziell dafür, Sie innerhalb der TCPA-Vorschriften zu halten.

## Fehlerbehebung

**Änderungen erscheinen nicht im Storefront:**
- Leeren Sie Ihren Browser-Cache
- Führen Sie eine Cache-Leerung aus dem Admin-Panel durch
- Prüfen Sie, ob der Wartungsmodus versehentlich aktiviert ist

**E-Mails werden nicht gesendet:**
- Prüfen Sie Ihre E-Mail-Anbieter-Einstellungen in der E-Mail-Konfiguration
- Stellen Sie sicher, dass der **E-Mail-Liefermodus** auf **Live** gesetzt ist
- Stellen Sie sicher, dass das **Test-Umleitungse-Mail** leer ist, wenn E-Mails an echte Empfänger gesendet werden sollen

**Währungsumrechnung funktioniert nicht:**
- Prüfen Sie, ob Ihr Wechselkursanbieter verbunden ist
- Prüfen Sie die API-Zugangsdaten in den Wechselkurseinstellungen
- Versuchen Sie, die Kurse manuell zu aktualisieren

**Marketing-E-Mails erreichen keine Kunden, die sich angemeldet haben:**
- Prüfen Sie, ob **Doppelte Opt-in für Marketing-E-Mails aktivieren** aktiviert ist – wenn ja, muss der Kunde auf den Bestätigungslink in der Verifizierungs-E-Mail klicken, bevor der Marketing-Versand wieder aufgenommen wird
- Bitten Sie den Kunden, den Spam-/Junk-Ordner nach der Bestätigungs-E-Mail zu prüfen
- Bestätigen Sie, dass die Marketing-Zustimmung des Kunden in seinen Präferenzen noch aktiv ist – ein Klick auf Abbestellen schaltet sie wieder aus

**Kunden sagen, sie können das Präferenzzentrum nicht finden:**
- Prüfen Sie, ob **Kundenpräferenzzentrum aktivieren** aktiviert ist – wenn es deaktiviert ist, wird der Dashboard-Link ausgeblendet und die Seite ist nach Design nicht verfügbar
- Der Abbestellungslink in jeder Marketing-E-Mail funktioniert immer unabhängig von dieser Einstellung, daher können Sie Kunden dort als Fallback hinweisen