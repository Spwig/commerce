---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
تم دعوتك للانضمام إلى {{ tier_name }} في {{ store_name }}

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
          أنت مدعو
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          انضم إلى {{ tier_name }} في {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">مرحباً {{ first_name|default:'there' }}،</mj-text>
        <mj-text>
          قام {{ invited_by }} بدعوتك للانضمام كعضو في {{ tier_name }} في {{ store_name }}.
          قبل دعوتك لفتح مزايا العضوية.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="قبول الدعوة" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          تنتهي صلاحية هذه الدعوة في {{ expires_at }}. إذا لم تكن تتوقعها، يمكنك تجاهل هذا البريد الإلكتروني.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
تم دعوتك للانضمام إلى {{ tier_name }} في {{ store_name }}

مرحباً {{ first_name|default:'there' }}،

قام {{ invited_by }} بدعوتك للانضمام كعضو في {{ tier_name }} في {{ store_name }}. قبل دعوتك لفتح مزايا العضوية.

قبل دعوتك: {{ accept_url }}

تنتهي صلاحية هذه الدعوة في {{ expires_at }}. إذا لم تكن تتوقعها، يمكنك تجاهل هذا البريد الإلكتروني.

تحتاج إلى مساعدة؟ تواصل مع {{ support_email }}