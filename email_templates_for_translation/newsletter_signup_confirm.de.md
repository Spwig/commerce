---
template_type: newsletter_signup_confirm
category: Newsletter
---

# Email Template: newsletter_signup_confirm

## Subject
Bitte bestätigen Sie Ihre Anmeldung bei {{ store_name }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="22px" font-weight="bold" color="{{ theme.color.text|default:'#1f2937' }}">
          Bestätigen Sie Ihre Anmeldung
        </mj-text>

        <mj-text font-size="16px" line-height="1.6" color="{{ theme.color.text|default:'#4b5563' }}">
          Vielen Dank für Ihre Anmeldung bei {{ store_name }}! Bitte bestätigen Sie Ihre E-Mail-Adresse, um unsere Neuigkeiten und Angebote zu erhalten.
        </mj-text>

        <mj-spacer height="30px" />

        <mj-button href="{{ confirmation_url }}" background-color="{{ theme.color.primary|default:'#2563eb' }}" color="#ffffff" font-size="18px" font-weight="bold" border-radius="6px" padding="18px 50px">
          Anmeldung bestätigen
        </mj-button>

        <mj-spacer height="30px" />

        <mj-section background-color="{{ theme.color.surface|default:'#f9fafb' }}" border-radius="8px" padding="15px">
          <mj-column>
            <mj-text font-size="14px" color="{{ theme.color.text|default:'#4b5563' }}">
              Sie können den Button nicht klicken? Kopieren Sie diesen Link und fügen Sie ihn in Ihren Browser ein:<br/>
              <span style="color: {{ theme.color.primary|default:'#2563eb' }}; font-family: 'Courier New', monospace;">{{ confirmation_url }}</span>
            </mj-text>
          </mj-column>
        </mj-section>

        <mj-spacer height="30px" />

        <mj-text font-size="14px" color="{{ theme.color.text_secondary|default:'#6b7280' }}">
          <strong>Warum bestätigen?</strong><br/>
          Die Bestätigung Ihrer E-Mail hilft uns sicherzustellen, dass Sie unsere Neuigkeiten wirklich wünschen, und hält Ihren Posteingang frei von Spam.
        </mj-text>

        <mj-spacer height="20px" />

        <mj-text font-size="13px" color="{{ theme.color.text_secondary|default:'#6b7280' }}" align="center">
          Sie haben sich nicht angemeldet? Sie können diese E-Mail bedenkenlos ignorieren.
        </mj-text>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Bestätigen Sie Ihre Anmeldung bei {{ store_name }}

Vielen Dank für Ihre Anmeldung bei {{ store_name }}! Bitte bestätigen Sie Ihre E-Mail-Adresse, um unsere Neuigkeiten und Angebote zu erhalten:

{{ confirmation_url }}

Die Bestätigung Ihrer E-Mail hilft uns sicherzustellen, dass Sie unsere Neuigkeiten wirklich wünschen, und hält Ihren Posteingang frei von Spam.

Sie haben sich nicht angemeldet? Sie können diese E-Mail bedenkenlos ignorieren.