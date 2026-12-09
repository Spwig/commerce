---
title: Überblick über das Affiliate-Programm
---

Die Funktion des Spwig-Affiliate-Programms ermöglicht es Ihnen, Partner zu gewinnen, die Ihre Produkte im Gegenzug für Provisionen bewerben. Dieser Marketingkanal erweitert Ihre Reichweite durch Influencer, Blogger, Content Creator und Markenbotschafter, die einzigartige Tracking-Links mit ihrem Publikum teilen. Wenn jemand auf den Link eines Affiliates klickt und einen Kauf tätigt, erhält der Affiliate eine Provision und Sie gewinnen einen Kunden.

Dieser Überblick erklärt, was das Affiliate-Programm ist, für wen es gedacht ist und wie Händler es nutzen, um ein Partnernetzwerk aufzubauen, das den Umsatz steigert.

![Händler-Dashboard](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Wichtige Konzepte

Das Verständnis dieser Grundbegriffe hilft Ihnen, Ihr Affiliate-Programm zu konfigurieren und zu verwalten:

| Begriff | Definition |
|------|------------|
| **Affiliate** | Ein Partner, der Ihre Produkte bewirbt und Provisionen auf vermittelte Verkäufe verdient |
| **Programm** | Eine Provisionsstruktur mit Sätzen, Regeln und Einstellungen (Sie können mehrere Programme erstellen) |
| **Tracking-Link** | Eine eindeutige URL, die den Code des Affiliates enthält (z. B. `yourstore.com/?ref=CODE`) |
| **Provision** | Die Zahlung, die ein Affiliate für einen vermittelten Verkauf erhält, berechnet auf Basis der Programmregeln |
| **Cookie-Lebensdauer** | Wie lange (in Tagen) der Tracking-Cookie nach einem Klick eines Kunden auf einen Affiliate-Link aktiv bleibt |
| **Auszahlung** | Eine Sammelzahlung, die mehrere genehmigte Provisionen auf einmal begleicht |
| **Händler-Dashboard** | Ihre Admin-Oberfläche zur Verwaltung von Programmen, Affiliates, Provisionen und Auszahlungen |
| **Affiliate-Portal** | Das öffentliche Dashboard, in dem Affiliates ihre Einnahmen einsehen, Tracking-Links abrufen und Auszahlungen beantragen können |

## Funktionsweise

Der Affiliate-Workflow folgt vier Hauptphasen:

### 1. Anmelden
Affiliates entdecken Ihr Programm und reichen Anträge über das öffentliche Affiliate-Portal unter `/affiliate/` in Ihrem Shop ein. Sie können für offene Programme **automatische Genehmigung** oder für Einladungs-Partnerschaften **manuelle Prüfung** aktivieren.

### 2. Genehmigen
Sie prüfen ausstehende Anträge unter **Marketing > Affiliates**. Prüfen Sie die Website, die Social-Media-Präsenz und die Zielgruppenpassung jedes Bewerbers, bevor Sie ihn genehmigen. Nach der Genehmigung erhält der Affiliate Anmeldeinformationen und kann auf sein Dashboard zugreifen.

### 3. Bewerben
Genehmigte Affiliates erhalten eindeutige Empfehlungslinks aus ihrem Portal. Sie teilen diese Links in Blogbeiträgen, sozialen Medien, E-Mail-Newslettern oder überall dort, wo sie mit ihrem Publikum in Kontakt treten. Spwig setzt einen Tracking-Cookie, wenn jemand auf den Link klickt.

### 4. Verdienen
Wenn ein Kunde innerhalb der Cookie-Lebensdauer in dem Browser bestellt, in dem er auf den Link geklickt hat, ordnet Spwig die Bestellung dem Affiliate zu. Wenn er auf Links mehrerer Affiliates geklickt hat, zählt der letzte Klick. Spwig erstellt die Provision, wenn die Bestellung zugestellt wird. Verkäufe an der Kasse, Abo-Verlängerungen und Bestellungen, die Sie selbst erstellen, generieren keine Provision. Sie prüfen und genehmigen Provisionen unter **Marketing > Provisionen** und veranlassen Auszahlungen, wenn Affiliates den Mindestauszahlungsbetrag erreichen.

## Überblick über den Händler-Workflow

Als Händler verwalten Sie den gesamten Programmlebenszyklus aus Ihrer Admin-Oberfläche:

### Programme erstellen
Beginnen Sie damit, ein oder mehrere Affiliate-Programme unter **Marketing > Affiliate-Programme** zu erstellen. Jedes Programm hat seine eigene Provisionsstruktur, Cookie-Lebensdauer und Genehmigungseinstellungen. Sie könnten beispielsweise separate Programme für Influencer (höhere Provision) und allgemeine Partner (niedrigere Provision) erstellen.

### Anträge prüfen
Neue Affiliate-Anträge erscheinen unter **Marketing > Affiliates** mit dem Status **Ausstehend**. Prüfen Sie jeden Antrag, um sicherzustellen, dass der Partner gut zu Ihrer Marke passt. Genehmigen Sie, um sein Konto zu aktivieren, oder lehnen Sie mit einer Begründung ab.

### Provisionen genehmigen
Wenn Affiliates Verkäufe generieren, erscheinen Provisionen unter **Marketing > Provisionen** mit dem Status **Ausstehend**. Prüfen Sie die verknüpfte Bestellung, um sicherzustellen, dass sie legitim ist (keine Selbstempfehlung, keine retournierte Bestellung), und genehmigen oder lehnen Sie sie entsprechend ab.

### Auszahlungen verarbeiten
Sobald Affiliates genehmigte Provisionen über Ihrem Mindestauszahlungsbetrag angesammelt haben, können Sie Sammelzahlungen unter **Marketing > Auszahlungen** verwalten. Spwig ist mit PayPal und Airwallex für automatisierte Auszahlungen integriert, oder Sie können manuelle Banküberweisungen erfassen.

## Übersicht des Affiliate-Workflows

Das Verständnis dafür, wie Affiliates Ihr Programm erleben, hilft Ihnen, ein besseres Onboarding und Support zu gestalten:

### Anmelden
Affiliates besuchen Ihr Affiliate-Portal, lesen die Programmdetails (Provisionssatz, Cookie-Lebensdauer, Auszahlungsbedingungen) und senden eine Bewerbung mit ihren Kontaktdaten und ihren Werbekanälen ein.

### Links erstellen
Nach der Genehmigung melden sich Affiliates in ihrem Dashboard an, um Tracking-Links zu generieren. Sie können generische Store-Links oder Links zu bestimmten Produkten/Kategorien erstellen, die sie bewerben möchten.

### Bewerben
Affiliates teilen ihre Tracking-Links überall dort, wo sie mit potenziellen Kunden in Kontakt treten – Blogbeiträge, YouTube-Videos, Instagram-Stories, E-Mail-Newsletter oder Vergleichsseiten.

### Auszahlungen anfordern
Affiliates verfolgen ihre Einnahmen in Echtzeit über das Dashboard des Affiliate-Portals. Wenn ihr genehmigtes Guthaben den Mindestauszahlungsbetrag erreicht, können sie eine Auszahlung anfordern.

## Wo Sie jede Funktion finden

| Funktion | Admin-Standort | Beschreibung |
|---------|---------------|-------------|
| **Programme** | Marketing > Affiliate-Programme | Erstellen und Konfigurieren von Provisionsstrukturen |
| **Affiliates** | Marketing > Affiliates | Bewerbungen prüfen, Affiliate-Konten verwalten |
| **Provisionen** | Marketing > Provisionen | Ausstehende Provisionen prüfen und genehmigen |
| **Auszahlungen** | Marketing > Auszahlungen | Sammelzahlungen an Affiliates verwalten |
| **Einstellungen** | Marketing > Affiliate-Einstellungen | Globale Einstellungen, Auszahlungsanbieter, Portal-Anpassung |
| **Dashboard** | Marketing > Affiliate-Dashboard | Analyseübersicht mit Klicks, Bestellungen und Provisionssummen |

Das für Affiliates bestimmte Portal ist automatisch unter `/affiliate/` auf der öffentlichen URL Ihres Shops verfügbar.

## Häufige Anwendungsfälle

Hier sind vier bewährte Wege, wie Händler das Spwig-Affiliate-Programm nutzen, um ihr Geschäft zu wachsen:

### Influencer-Partnerschaften
Partner mit Social-Media-Influencern, die engagierte Zielgruppen in Ihrer Nische haben. Bieten Sie höhere Provisionssätze (15–20 %), um hochwertige Influencer anzuziehen, die erheblichen Traffic generieren können. Verwenden Sie Tracking-Links, um die ROI für jede Partnerschaft zu messen.

### Markenbotschafter
Bauen Sie ein Netzwerk aus loyalen Kunden auf, die zu Markenbefürwortern werden. Bieten Sie diesen Stammkunden Affiliate-Konten an, damit sie Provisionen verdienen können, wenn sie Freunde und Familie weiterempfehlen. Dies funktioniert besonders gut für Nischenprodukte mit leidenschaftlichen Communities.

### Content-Creator
Rekrutieren Sie Blogger, YouTuber und Podcaster, die Kaufanleitungen, Rezensionen oder Vergleichsinhalte erstellen. Affiliates mit Evergreen-Content können Monat für Monat konstante Empfehlungen generieren.

### Empfehlungsnetzwerke
Erlauben Sie bestehenden Kunden, Ihrem Programm beizutreten und Provisionen zu verdienen, indem sie Produkte teilen, die sie lieben. Dies erzeugt eine virale Schleife, in der zufriedene Kunden zu Promotern werden und neue Kunden anziehen, die ihrerseits auch Affiliates werden können.

## Tipps

- **Mit einem Programm beginnen** — Erstellen Sie ein allgemeines Partnerprogramm mit einem Provisionssatz von 10 % und einer Cookie-Lebensdauer von 30 Tagen.

Sie können später spezialisierte Programme hinzufügen, sobald Sie verstehen, welche Partner am besten abschneiden.
- **Klare Erwartungen setzen** — Dokumentieren Sie Ihren Genehmigungsprozess, Ihre Provisionszeiträume und Ihren Auszahlungsplan im Affiliate-Portal.

Transparenz schafft Vertrauen und reduziert Support-Anfragen.
- **Auf Betrug achten** — Prüfen Sie Provisionen sorgfältig auf Warnsignale wie Selbstempfehlungen (Affiliates, die über ihre eigenen Links kaufen), ungewöhnlich hohe Rückgaberaten oder verdächtige Klickmuster.

Lehnen Sie betrügerische Provisionen sofort ab.
- **Regelmäßig kommunizieren** — Senden Sie Ihren Affiliates monatliche Updates mit Programmnews, Highlights des Werbeplans und Anerkennung für Top-Performer.


Aktive Kommunikation hält Affiliates engagiert und motiviert zum Weiterempfehlen.
- **Für mobile Geräte optimieren** — Die meisten Affiliates teilen Links in sozialen Medien, wo die Mehrheit der Klicks von mobilen Geräten stammt.

Testen Sie Ihren Checkout-Prozess auf Smartphones, um eine reibungslose Erfahrung für verwiesene Kunden sicherzustellen.
- **Kreative Assets bereitstellen** — Erleichtern Sie Affiliates die Bewerbung Ihrer Produkte, indem Sie Bannerbilder, Produktfotos und vorformulierte Texte bereitstellen, die sie in ihren Inhalten verwenden können.