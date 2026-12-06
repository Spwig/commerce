---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Update zu Ihrer {{ tier_name }}-Mitgliedschaftsanfrage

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
        <mj-text font-size="16px">Hallo {{ first_name }},</mj-text>
        <mj-text>
          Vielen Dank für Ihr Interesse an {{ tier_name }} bei {{ store_name }}. Wir können Ihre Mitgliedschaftsanfrage derzeit nicht genehmigen.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Update zu Ihrer {{ tier_name }}-Mitgliedschaftsanfrage

Hallo {{ first_name }},

Vielen Dank für Ihr Interesse an {{ tier_name }} bei {{ store_name }}. Wir können Ihre Mitgliedschaftsanfrage derzeit nicht genehmigen.

{{ review_note }}

Benötigen Sie Hilfe? Kontaktieren Sie {{ support_email }}