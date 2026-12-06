---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Aggiornamento sulla tua richiesta di iscrizione a {{ tier_name }}

## HTML Content
<mjml>
  <mj-head>
    <mj-attributes>
      <mj-all font-family="'Helvetica Neue', Helvetica, Arial, sans-serif" />
      <mj-text font-size="14px" color="#333333" line-height="20px" />
      <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px" />
    </mj-attributes>
  </mj-head>
  <mj-body background-color="{{ theme.color.background_secondary|default:'#f9fafb' }}">
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Ciao {{ first_name }},</mj-text>
        <mj-text>
          Grazie per il tuo interesse per {{ tier_name }} su {{ store_name }}. Al momento non siamo in grado di approvare la tua richiesta di iscrizione.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Aggiornamento sulla tua richiesta di iscrizione a {{ tier_name }}

Ciao {{ first_name }},

Grazie per il tuo interesse per {{ tier_name }} su {{ store_name }}. Al momento non siamo in grado di approvare la tua richiesta di iscrizione.

{{ review_note }}

Hai bisogno di aiuto? Contatta {{ support_email }}