---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Sei invitato a unirti a {{ tier_name }} su {{ store_name }}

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
    <mj-section background-color="{{ theme.color.primary|default:'#2563eb' }}" padding="30px 20px">
      <mj-column>
        <mj-text font-size="28px" font-weight="bold" color="#ffffff" align="center">
          Sei Invitato
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Unisciti a {{ tier_name }} su {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Ciao {{ first_name|default:'caro/a' }},</mj-text>
        <mj-text>
          {{ invited_by }} ti ha invitato a diventare un membro {{ tier_name }} su {{ store_name }}.
          Accetta il tuo invito per sbloccare i vantaggi per i membri.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Accetta Invito" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Questo invito scade il {{ expires_at }}. Se non te lo aspettavi, puoi ignorare questa email.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Sei invitato a unirti a {{ tier_name }} su {{ store_name }}

Ciao {{ first_name|default:'caro/a' }},

{{ invited_by }} ti ha invitato a diventare un membro {{ tier_name }} su {{ store_name }}. Accetta il tuo invito per sbloccare i vantaggi per i membri.

Accetta il tuo invito: {{ accept_url }}

Questo invito scade il {{ expires_at }}. Se non te lo aspettavi, puoi ignorare questa email.

Hai bisogno di aiuto? Contatta {{ support_email }}