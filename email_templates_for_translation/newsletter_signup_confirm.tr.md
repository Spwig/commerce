---
template_type: newsletter_signup_confirm
category: Newsletter
---

# Email Template: newsletter_signup_confirm

## Subject
{{ store_name }} aboneliğinizi lütfen onaylayın

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="22px" font-weight="bold" color="{{ theme.color.text|default:'#1f2937' }}">
          Aboneliğinizi onaylayın
        </mj-text>

        <mj-text font-size="16px" line-height="1.6" color="{{ theme.color.text|default:'#4b5563' }}">
          {{ store_name }}'dan haber almak için kaydolduğunuz için teşekkürler! Güncellemelerimizi ve tekliflerimizi almaya başlamak için lütfen e-posta adresinizi onaylayın.
        </mj-text>

        <mj-spacer height="30px" />

        <mj-button href="{{ confirmation_url }}" background-color="{{ theme.color.primary|default:'#2563eb' }}" color="#ffffff" font-size="18px" font-weight="bold" border-radius="6px" padding="18px 50px">
          Aboneliği onayla
        </mj-button>

        <mj-spacer height="30px" />

        <mj-section background-color="{{ theme.color.surface|default:'#f9fafb' }}" border-radius="8px" padding="15px">
          <mj-column>
            <mj-text font-size="14px" color="{{ theme.color.text|default:'#4b5563' }}">
              Düğmeye tıklayamıyor musunuz? Bu bağlantıyı tarayıcınıza kopyalayıp yapıştırın:<br/>
              <span style="color: {{ theme.color.primary|default:'#2563eb' }}; font-family: 'Courier New', monospace;">{{ confirmation_url }}</span>
            </mj-text>
          </mj-column>
        </mj-section>

        <mj-spacer height="30px" />

        <mj-text font-size="14px" color="{{ theme.color.text_secondary|default:'#6b7280' }}">
          <strong>Neden onaylayın?</strong><br/>
          E-posta adresinizi onaylamak, güncellemelerimizi gerçekten istediğinizden emin olmamıza yardımcı olur ve gelen kutunuzu gereksiz e-postalardan korur.
        </mj-text>

        <mj-spacer height="20px" />

        <mj-text font-size="13px" color="{{ theme.color.text_secondary|default:'#6b7280' }}" align="center">
          Kaydolmadıysanız, bu e-postayı güvenle yok sayabilirsiniz.
        </mj-text>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
{{ store_name }} aboneliğinizi lütfen onaylayın

{{ store_name }}'dan haber almak için kaydolduğunuz için teşekkürler! Güncellemelerimizi ve tekliflerimizi almaya başlamak için lütfen e-posta adresinizi onaylayın:

{{ confirmation_url }}

E-posta adresinizi onaylamak, güncellemelerimizi gerçekten istediğinizden emin olmamıza yardımcı olur ve gelen kutunuzu gereksiz e-postalardan korur.

Kaydolmadıysanız, bu e-postayı güvenle yok sayabilirsiniz.