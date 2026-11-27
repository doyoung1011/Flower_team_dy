// 회원가입 · 이메일 인증번호 발송 버튼 이벤트
const emailButton = document.querySelector(
    '[data-action="send-email-code"]'
)

// 통합 회원가입 화면에서만 발송 버튼 연결
if (document.querySelector('#signup-form') && emailButton) {
    emailButton.addEventListener('click', async () => {
        clearVerification()
        try {
            const data = await sendVerification('/auth/email/send', {user_email: emailInput.value})
            verificationFeedback.textContent = data.message
        } catch (error) {
            verificationFeedback.textContent = '이메일 발송에 실패했습니다.'
        }
    })
}
