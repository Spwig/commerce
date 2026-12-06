---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Вас пригласили присоединиться к {{ tier_name }} в {{ store_name }}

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
          Вас пригласили
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Присоединяйтесь к {{ tier_name }} в {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Привет, {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} пригласил вас стать членом {{ tier_name }} в {{ store_name }}.
          Примите приглашение, чтобы получить преимущества члена.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Принять приглашение" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Это приглашение истекает  {{ expires_at }}. Если вы не ждали его, вы можете проигнорировать это письмо.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Вас пригласили присоединиться к {{ tier_name }} в {{ store_name }}

Привет, {{ first_name|default:'there' }},

{{ invited_by }} пригласил вас стать членом {{ tier_name }} в {{ store_name }}. Примите приглашение, чтобы получить преимущества члена.

Примите приглашение: {{ accept_url }}

Это приглашение истекает  {{ expires_at }}. Если вы не ждали его, вы можете проигнорировать это письмо.

Нужна помощь? Свяжитесь с {{ support_email }}

Помните: сохраняйте все синтаксис шаблонов Django ({{ }}, {% %}), все теги MJML (<mj-*>), все атрибуты HTML и все эмодзи.