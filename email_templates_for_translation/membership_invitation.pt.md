---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Você foi convidado para se juntar ao {{ tier_name }} na {{ store_name }}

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
          Você foi convidado
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Junte-se ao {{ tier_name }} na {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Olá {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} o convidou para se tornar um membro {{ tier_name }} na {{ store_name }}.
          Aceite o convite para desbloquear os benefícios de membro.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Aceitar Convite" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Este convite expira em {{ expires_at }}. Se você não esperava este e-mail, pode ignorá-lo.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Você foi convidado para se juntar ao {{ tier_name }} na {{ store_name }}

Olá {{ first_name|default:'there' }},

{{ invited_by }} o convidou para se tornar um membro {{ tier_name }} na {{ store_name }}. Aceite o convite para desbloquear os benefícios de membro.

Aceite seu convite: {{ accept_url }}

Este convite expira em {{ expires_at }}. Se você não esperava este e-mail, pode ignorá-lo.

Precisa de ajuda? Entre em contato com {{ support_email }}

Lembrete: Preserve TODA a sintaxe de template Django ({{ }}, {% %}), todos os tags MJML (<mj-*>), todos os atributos HTML e todos os emojis.