// 비밀번호 재설정 화면 이벤트 연결 예정
const phoneInput = document.querySelector('#recovery-phone')
const emailInput = document.querySelector('#recovery-email')
const codeInput = document.querySelector('#recovery-code')

const phoneDisplay = document.querySelector('#recovery-phone-display')
const phoneCode = document.querySelector('#recovery-phone-code')

const verificationFeedback = document.querySelector('#recovery-feedback')
const resultArea = document.querySelector('#recovery-result')
const userIdInput = document.querySelector('#recovery-id')
const passwordInput = document.querySelector('#new-password')
const passwordConfirmInput = document.querySelector('#new-password-confirm')
const resultFeedback = document.querySelector('#recovery-result-feedback')

let verified = false

function selectedMethod() {
    return document.querySelector('input[name="verification_method"]:checked').value
}

async function postForm(url, values) {
    const formData = new FormData()
    
    for (const key in values) {
        formData.append(key, values[key])
    }

    const response = await fetch(url, { method: 'POST', body: formData })
    const data = await response.json()

    if (!response.ok) {
        throw new Error(data.message || '요청 처리에 실패했습니다.')
    }

    return data
}

function resetVerification() {
    verified = false
    codeInput.value = ''
    phoneCode.textContent = ''
    phoneDisplay.hidden = true
    resultArea.hidden = true
    passwordInput.value = ''
    passwordConfirmInput.value = ''
    verificationFeedback.textContent = ''
    resultFeedback.textContent = ''
}

userIdInput.addEventListener('input', resetVerification)
phoneInput.addEventListener('input', () => {
    phoneInput.value = phoneInput.value.replace(/[^0-9]/g, '')
    resetVerification()
})
emailInput.addEventListener('input', resetVerification)
document.querySelectorAll('input[name="verification_method"]').forEach((radio) => {
    radio.addEventListener('change', resetVerification)
})

document.querySelector('[data-action="send-phone-code"]').
addEventListener('click', async () => {
    resetVerification()

    try {
        const data = await postForm(
            '/auth/recovery/phone/send',
            {
                user_phone: phoneInput.value,
                purpose: 'reset_password',
                user_id: userIdInput.value.trim()
            }
        )

        verificationFeedback.textContent = data.message

        if (data.success) {
            phoneCode.textContent = data.code
            phoneDisplay.hidden = false
        }

    } catch (error) {
        verificationFeedback.textContent = error.message
    }
})

document.querySelector('[data-action="send-email-code"]').addEventListener('click', async () => {
    resetVerification()

    try {
        const data = await postForm('/auth/recovery/email/send', {
            user_email: emailInput.value,
            purpose: 'reset_password',
            user_id: userIdInput.value.trim()
        })
        verificationFeedback.textContent = data.message
    } catch (error) {
        verificationFeedback.textContent = error.message
    }
})

document.querySelector(
    '[data-action="verify-recovery-code"]'
).addEventListener('click', async () => {

    const method = selectedMethod()

    const url = method === 'phone'
        ? '/auth/recovery/phone/verify'
        : '/auth/recovery/email/verify'

    const values = method === 'phone'
        ? {
            user_phone: phoneInput.value,
            verification_code: phoneCode.textContent,
            purpose: 'reset_password',
            user_id: userIdInput.value.trim()
        }
        : {
            user_email: emailInput.value,
            verification_code: codeInput.value,
            purpose: 'reset_password',
            user_id: userIdInput.value.trim()
        }

    try {
        const data = await postForm(url, values)

        verified = data.success === true
        verificationFeedback.textContent = data.message

        // 인증 성공 후 아이디 조회
        if (verified) {
            resultArea.hidden = false
        } else {
            resultArea.hidden = true
        }

    } catch (error) {
        verified = false
        verificationFeedback.textContent = error.message
    }
})

document.querySelector(
    '[data-action="reset-password"]'
).addEventListener('click', async () => {

    if (!verified) {
        resultFeedback.textContent = '본인 인증이 필요합니다.'
        return
    }

    if (!passwordInput.value) {
        resultFeedback.textContent = '새 비밀번호를 입력해주세요.'
        return
    }

    if (passwordInput.value !== passwordConfirmInput.value) {
        resultFeedback.textContent = '비밀번호가 일치하지 않습니다.'
        return
    }

    try {
        const data = await postForm(
            '/auth/reset-password',
            {
                new_password: passwordInput.value,
                new_password_confirm: passwordConfirmInput.value
            }
        )

        if (data.success) {
            window.location.href = '/auth/login'
        } else {
            resultFeedback.textContent = data.message
        }

    } catch (error) {
        resultFeedback.textContent = error.message
    }
})
