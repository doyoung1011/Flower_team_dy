// 회원가입 인증 흐름을 마이페이지 화면에 이식
const verificationPage = document.querySelector('#mypage-verification')
if (verificationPage) {
    const phoneInput = document.querySelector('#mypage-phone')
    const emailInput = document.querySelector('#mypage-email')
    const codeInput = document.querySelector('#mypage-verification-code')
    const verificationFeedback = document.querySelector('#mypage-verification-feedback')

    function selectedMethod() {
        return document.querySelector('input[name="verification_method"]:checked').value
    }

    function clearVerification() {
        codeInput.value = ''
        verificationFeedback.textContent = ''
    }

    phoneInput.addEventListener('input', clearVerification)
    emailInput.addEventListener('input', clearVerification)
    document.querySelectorAll('input[name="verification_method"]').forEach((radio) => {
        radio.addEventListener('change', clearVerification)
    })

    // 기존 회원가입과 동일한 FormData 전송 방식
    async function sendVerification(url, values) {
        const formData = new FormData()
        for (const key in values) {
            formData.append(key, values[key])
        }
        const response = await fetch(url, {method: 'POST', body: formData})
        return await response.json()
    }

    document.querySelector('[data-action="send-phone-code"]').addEventListener('click', async () => {
        clearVerification()
        try {
            const data = await sendVerification('/mypage/phone/send', {user_phone: phoneInput.value})
            verificationFeedback.textContent = data.message
            // OCTOMO는 직접 문자를 보내므로 발급된 문구를 표시
            if (data.success) codeInput.value = data.code
        } catch (error) {
            verificationFeedback.textContent = '휴대폰 인증 문구 발급에 실패했습니다.'
        }
    })

    document.querySelector('[data-action="send-email-code"]').addEventListener('click', async () => {
        clearVerification()
        try {
            const data = await sendVerification('/mypage/email/send', {user_email: emailInput.value})
            verificationFeedback.textContent = data.message
        } catch (error) {
            verificationFeedback.textContent = '이메일 발송에 실패했습니다.'
        }
    })

    document.querySelector('[data-action="verify-mypage-code"]').addEventListener('click', async () => {
        const method = selectedMethod()
        const url = method === 'phone' ? '/mypage/phone/verify' : '/mypage/email/verify'
        const values = method === 'phone'
            ? {user_phone: phoneInput.value, verification_code: codeInput.value}
            : {user_email: emailInput.value, verification_code: codeInput.value}
        try {
            const data = await sendVerification(url, values)
            verificationFeedback.textContent = data.message
        } catch (error) {
            verificationFeedback.textContent = '인증 확인에 실패했습니다.'
        }
    })
}
