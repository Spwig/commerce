---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
{{ tier_name }}メンバーシップ申請の更新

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
        <mj-text font-size="16px">{{ first_name }}様,</mj-text>
        <mj-text>
          {{ store_name }}における{{ tier_name }}へのご関心ありがとうございます。現在のところ、メンバーシップ申請の承認は行えません。
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Your {{ tier_name }} membership request update

{{ first_name }}様,

{{ store_name }}における{{ tier_name }}へのご関心ありがとうございます。現在のところ、メンバーシップ申請の承認は行えません。

{{ review_note }}

ご質問がございましたら、{{ support_email }}にお問い合わせください