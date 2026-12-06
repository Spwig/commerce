---
title: Domain- & SSL-Konfiguration
---

Dieser Leitfaden erklärt, wie Sie eine benutzerdefinierte Domain mit Ihrem Spwig-Shop verbinden und SSL-Zertifikate für sicheren HTTPS-Zugriff einrichten. Sie können eine Domain während der Installation konfigurieren oder sie später hinzufügen.

> **Wer dies ändern kann:** Domain & SSL steuert die Webadresse Ihres Shops und dessen Sicherheitszertifikat, daher können nur Superuser-Konten (Shopbesitzer) dies verwalten. Keine Mitarbeiterrolle gewährt Zugriff, und Mitarbeiter sehen den Tab **Domain & SSL** in den Site-Einstellungen nicht.

## Hinzufügen einer Domain nach der Installation

Wenn Sie Spwig ohne Domain installiert haben (unter Verwendung der IP-Adresse des Servers), können Sie jederzeit eine hinzufügen.

### Schritt 1: DNS einrichten

Bei Ihrem Domain-Registrar oder DNS-Anbieter:

1. Erstellen Sie einen **A-Eintrag**, der Ihre Domain (oder Subdomain) auf die IP-Adresse Ihres Servers verweist
2. Wenn Sie eine Subdomain wie `shop.example.com` verwenden, erstellen Sie den A-Eintrag für `shop`
3. Warten Sie auf die DNS-Propagation — dies dauert in der Regel 5–60 Minuten

Prüfen Sie, ob der DNS-Eintrag funktioniert:

```bash
dig +short shop.example.com
```

Dies sollte die IP-Adresse Ihres Servers zurückgeben.

### Schritt 2: Das Domain-Konfigurationsskript ausführen

Melden Sie sich per SSH auf Ihrem Server an und navigieren Sie zu Ihrem Spwig-Installationsverzeichnis:

```bash
./configure-domain.sh
```

Das Skript wird:

1. Nach Ihrem Domainnamen fragen
2. Prüfen, ob der DNS auf Ihren Server verweist
3. Die Konfiguration des Shops aktualisieren
4. Ein kostenloses SSL-Zertifikat von Let's Encrypt beantragen
5. Den Webserver so konfigurieren, dass HTTPS verwendet wird
6. Die relevanten Dienste neu starten

Ihr Shop ist jetzt unter `https://yourdomain.com` erreichbar.

### Schritt 3: Shop-Einstellungen aktualisieren

Nach dem Hinzufügen einer Domain melden Sie sich in Ihrem Admin-Panel an und gehen zu **Store Settings**. Stellen Sie sicher, dass die **Store URL** Ihrer neuen Domain entspricht. Dies stellt sicher, dass E-Mails, Rechnungen und Links die korrekte Adresse verwenden.

## SSL-Zertifikate

### Automatisches SSL (Let's Encrypt)

Im **Standalone-Modus** beantragt der Installer automatisch ein kostenloses SSL-Zertifikat von Let's Encrypt. Diese Zertifikate:

- Werden von allen gängigen Browsern vertraut
- Sind 90 Tage gültig
- Werden automatisch erneuert — eine Erneuerungsprüfung wird täglich ausgeführt, und Zertifikate werden erneuert, wenn weniger als 30 Tage verbleiben
- Decken Ihre exakte Domain ab (z. B. `shop.example.com`)

Sie müssen die Erneuerung nicht manuell verwalten.

### Selbstsignierte Zertifikate

In einigen Situationen verwendet Spwig stattdessen ein selbstsigniertes Zertifikat:

- Installationen im **Lokalmodus** (Entwicklung/Test)
- Wenn Let's Encrypt Ihren Server nicht erreichen kann (Firewall blockiert Port 80, DNS noch nicht propagiert)
- Wenn keine Domain konfiguriert ist (Zugriff nur über IP)

Selbstsignierte Zertifikate verschlüsseln den Datenverkehr, werden aber von Browsern nicht vertraut — Besucher sehen eine Sicherheitswarnung. Dies ist für Tests akzeptabel, sollte aber nicht in der Produktion verwendet werden.

### SSL im Sidecar-Modus

Im **Sidecar-Modus** übernimmt Ihr vorhandener Webserver (Apache, Nginx, Caddy usw.) die SSL-Terminierung. Spwig läuft auf einem HTTP-Port hinter Ihrem Proxy. Konfigurieren Sie SSL auf Ihrem Haupt-Webserver wie üblich.

Der Installer generiert einen Proxy-Konfigurationsblock, den Sie Ihrem Webserver hinzufügen können. Für Nginx sieht er ähnlich aus wie:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Ändern Ihrer Domain

Um auf eine andere Domain umzusteigen:

1. Richten Sie DNS für die neue Domain ein (A-Eintrag, der auf Ihren Server verweist)
2. Führen Sie `./configure-domain.sh` erneut mit der neuen Domain aus
3. Das Skript aktualisiert alle Konfigurationen, beantragt ein neues Zertifikat und startet die Dienste neu
4. Aktualisieren Sie **Store Settings** im Admin-Panel mit der neuen URL

Ihre alte Domain wird aufhören zu funktionieren, sobald die Konfiguration aktualisiert wurde.

## Fehlerbehebung

### "DNS-Validierung fehlgeschlagen"

Das configure-domain-Skript prüft, ob Ihre Domain auf Ihren Server verweist, bevor ein Zertifikat beantragt wird. Wenn diese Prüfung fehlschlägt:

- Prüfen Sie mit `dig +short yourdomain.com`, ob der A-Eintrag korrekt ist
- Warten Sie noch einige Minuten auf die DNS-Propagation
- Stellen Sie sicher, dass Sie die exakte Domain oder Subdomain konfigurieren (keine Wildcard)

### "Let's Encrypt-Ratenlimit erreicht"

Let's Encrypt begrenzt Zertifikatsanfragen auf 5 pro Domain pro Woche. Wenn Sie dieses Limit erreichen:

- Warten Sie 7 Tage, bevor Sie es erneut versuchen
- Verwenden Sie in der Zwischenzeit eine andere Subdomain
- Der Shop bleibt während der Wartezeit über HTTP oder mit einem selbstsignierten Zertifikat erreichbar

### "Port 80 ist nicht erreichbar"

Let's Encrypt muss sich über Port 80 mit Ihrem Server verbinden, um den Domainbesitz zu verifizieren. Stellen Sie sicher, dass:

- Ihre Firewall eingehenden TCP-Verkehr auf Port 80 zulässt
- Keine andere Anwendung Port 80 blockiert
- Die Sicherheitsgruppe oder das Netzwerk-Firewall Ihres Cloud-Anbieters Port 80 zulässt

### Fehlschläge bei der Zertifikatsverlängerung

Wenn die automatische Verlängerung fehlschlägt, läuft das Zertifikat nach 90 Tagen ab. Um es manuell zu verlängern:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Prüfen Sie bei einem Fehlschlag das Verlängerungsprotokoll für Details. Die häufigste Ursache ist, dass Port 80 durch eine Firewall-Änderung nach der initialen Installation blockiert wird.