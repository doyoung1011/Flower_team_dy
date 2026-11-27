// 회원가입 · 휴대폰 인증 문구 발급 버튼 이벤트

// 통합 회원가입 화면에서만 휴대폰 인증 문구 발급 버튼 연결
const phoneButton = document.querySelector('[data-action="send-phone-code"]')
if (document.querySelector('#signup-form') && phoneButton) {
    phoneButton.addEventListener('click', async () => {
        clearVerification()
        try {
            const data = await sendVerification('/auth/phone/send', {user_phone: phoneInput.value})
            verificationFeedback.textContent = data.message
            // 휴대폰은 OCTOMO로 직접 문자를 보내기 때문에 인증 문구를 미리 보여줌
            if (data.success) codeInput.value = data.code
        } catch (error) {
            verificationFeedback.textContent = '휴대폰 인증 문구 발급에 실패했습니다.'
        }
    })
}
