---
template_type: newsletter_signup_confirm
category: Newsletter
---

# Email Template: newsletter_signup_confirm

## Subject
{{ store_name }} の購読を確認してください

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="22px" font-weight="bold" color="{{ theme.color.text|default:'#1f2937' }}">
          購読の確認
        </mj-text>

        <mj-text font-size="16px" line-height="1.6" color="{{ theme.color.text|default:'#4b5563' }}">
          {{ store_name }} のお知らせを受け取るための登録ありがとうございます。メールアドレスを確認していただき、私たちのアップデートやオファーの受信を開始してください。
        </mj-text>

        <mj-spacer height="30px" />

        <mj-button href="{{ confirmation_url }}" background-color="{{ theme.color.primary|default:'#2563eb' }}" color="#ffffff" font-size="18px" font-weight="bold" border-radius="6px" padding="18px 50px">
          購読を確認する
        </mj-button>

        <mj-spacer height="30px" />

        <mj-section background-color="{{ theme.color.surface|default:'#f9fafb' }}" border-radius="8px" padding="15px">
          <mj-column>
            <mj-text font-size="14px" color="{{ theme.color.text|default:'#4b5563' }}">
              ボタンをクリックできない場合は、このリンクをコピーしてブラウザに貼り付けてください：<br/>
              <span style="color: {{ theme.color.primary|default:'#2563eb' }}; font-family: 'Courier New', monospace;">{{ confirmation_url }}</span>
            </mj-text>
          </mj-column>
        </mj-section>

        <mj-spacer height="30px" />

        <mj-text font-size="14px" color="{{ theme.color.text_secondary|default:'#6b7280' }}">
          <strong>なぜ確認が必要ですか？</strong><br/>
          メールアドレスの確認により、本当に私たちのアップデートを希望しているかを確認でき、受信トレイをスパムから守ることができます。
        </mj-text>

        <mj-spacer height="20px" />

        <mj-text font-size="13px" color="{{ theme.color.text_secondary|default:'#6b7280' }}" align="center">
          登録していない場合は、このメールを無視していただいて構いません。
        </mj-text>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
{{ store_name }} の購読を確認してください

{{ store_name }} のお知らせを受け取るための登録ありがとうございます。メールアドレスを確認していただき、私たちのアップデートやオファーの受信を開始してください：

{{ confirmation_url }}

メールアドレスの確認により、本当に私たちのアップデートを希望しているかを確認でき、受信トレイをスパムから守ることができます。

登録していない場合は、このメールを無視していただいて構いません。