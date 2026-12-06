---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Actualización sobre su solicitud de membresía en {{ tier_name }}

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
        <mj-text font-size="16px">Hola {{ first_name }},</mj-text>
        <mj-text>
          Gracias por su interés en {{ tier_name }} en {{ store_name }}. No podemos aprobar su solicitud de membresía por el momento.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Update on your {{ tier_name }} membership request

Hi {{ first_name }},

Thank you for your interest in {{ tier_name }} at {{ store_name }}. We're unable to approve your membership request at this time.

{{ review_note }}

Need help? Contact {{ support_email }}