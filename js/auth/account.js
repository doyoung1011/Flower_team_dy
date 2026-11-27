// 회원가입 · 계정 정보 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
const signupForm = document.querySelector('#signup-form')
const signupFeedback = document.querySelector('#signup-feedback')
const signupId = document.querySelector('#signup-id')
const checkIdButton = document.querySelector('[data-action="check-username"]')
const signupIdFeedback = document.querySelector('#signup-id-feedback')
const availableMessage = signupIdFeedback.querySelector('[data-state="available"]')
const unavailableMessage = signupIdFeedback.querySelector('[data-state="unavailable"]')

if (signupForm) {
    signupForm.addEventListener('submit', async (event) => {
        // form 기본 제출 방지
        event.preventDefault()

        const password = document.getElementById('signup-pw').value
        const confirmation = document.getElementById('signup-pw-confirm').value

        // 이전 오류 메시지 초기화
        signupFeedback.textContent = ''
        signupFeedback.hidden = true

        // 필수 약관 동의 여부 확인
        if (sessionStorage.getItem('flower_signup_terms') !== 'accepted') {
            event.preventDefault()
            signupFeedback.textContent = '필수 약관에 먼저 동의해 주세요.'
            signupFeedback.hidden = false
            return
        }

        // 비밀번호 일치 여부 확인
        if (password !== confirmation) {
            event.preventDefault()
            signupFeedback.textContent = '비밀번호가 일치하지 않습니다.'
            signupFeedback.hidden = false
            return
        }

        try {

            // form 내부 입력값 수집
            const formData = new FormData(signupForm)

            // 서버에 회원가입 요청
            const response = await fetch('/auth/account', {
                method: 'POST',
                body: formData
            })

            // 서버의 JSON 응답 받기
            const data = await response.json()

            // 회원가입 실패
            if (!response.ok || !data.success) {
                signupFeedback.textContent =
                    data.message || '회원가입에 실패했습니다.'

                signupFeedback.hidden = false
                return
            }

            // 계정 정보 임시 저장 성공 시 인증 단계로 이동
            window.location.href = data.redirect

        } catch (error) {

            // 서버 통신 오류
            signupFeedback.textContent =
                '회원가입 처리 중 오류가 발생했습니다.'

            signupFeedback.hidden = false

            console.error(error)
        }
    })
}

// 아이디 중복 확인 버튼 클릭 이벤트
checkIdButton.addEventListener('click', async () => {
    const userId = signupId.value.trim()

    availableMessage.hidden = true
    unavailableMessage.hidden = true

    if (!userId) {
        unavailableMessage.textContent = '아이디를 입력해주세요'
        unavailableMessage.hidden = false
        return
    }

    try {
        const params = new URLSearchParams({user_id: userId})
        const response = await fetch(`/auth/check-id?${params}`)

        if (!response.ok) {
            throw new Error('아이디 중복 확인 요청 실패')
        }

        const data = await response.json()

        if (signupId.value.trim() !== userId) {
            return
        }

        if (data.success) {
            availableMessage.textContent = data.message
            availableMessage.hidden = false
        }

        else {
            unavailableMessage.textContent = data.message
            unavailableMessage.hidden = false
        }
    } catch (error) {

        // 서버 통신 오류
        unavailableMessage.textContent = '중복 확인 중 오류가 발생했습니다.'
        unavailableMessage.hidden = false

        console.error(error)
    }
})

// 통합 회원가입 휴대폰/이메일 인증
const phoneInput = document.querySelector('#signup-phone')
const emailInput = document.querySelector('#signup-email')
const codeInput = document.querySelector('#signup-verification-code')
const verificationFeedback = document.querySelector('#signup-verification-feedback')

let verifiedMethod = null
let verifiedTarget = null

function selectedMethod() {
    return document.querySelector('input[name="verification_method"]:checked').value
}

function selectedTarget() {
    if (selectedMethod() === 'phone') {
        return phoneInput.value.replace(/-/g, '')
    }
    return emailInput.value.trim().toLowerCase()
}

// 입력한 연락처가 바뀌면 기존 인증은 사용하지 않음
function clearVerification() {
    verifiedMethod = null
    verifiedTarget = null
    codeInput.value = ''
    verificationFeedback.textContent = ''
}

phoneInput.addEventListener('input', clearVerification)
emailInput.addEventListener('input', clearVerification)
document.querySelectorAll('input[name="verification_method"]').forEach((radio) => {
    radio.addEventListener('change', clearVerification)
})

// 기존 Form() 라우터에 FormData로 값을 전달
async function sendVerification(url, values) {
    const formData = new FormData()
    for (const key in values) {
        formData.append(key, values[key])
    }
    const response = await fetch(url, { method: 'POST', body: formData })
    return await response.json()
}

document.querySelector('[data-action="send-phone-code"]').addEventListener('click', async () => {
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

document.querySelector('[data-action="send-email-code"]').addEventListener('click', async () => {
    clearVerification()
    try {
        const data = await sendVerification('/auth/email/send', {user_email: emailInput.value})
        verificationFeedback.textContent = data.message
    } catch (error) {
        verificationFeedback.textContent = '이메일 발송에 실패했습니다.'
    }
})

document.querySelector('[data-action="verify-signup-code"]').addEventListener('click', async () => {
    const method = selectedMethod()
    const target = selectedTarget()
    const url = method === 'phone' ? '/auth/phone/verify' : '/auth/email/verify'
    const values = method === 'phone'
        ? {user_phone: phoneInput.value, verification_code: codeInput.value}
        : {user_email: emailInput.value, verification_code: codeInput.value}

    try {
        const data = await sendVerification(url, values)
        verificationFeedback.textContent = data.message
        if (data.success) {
            verifiedMethod = method
            verifiedTarget = target
        }
    } catch (error) {
        verificationFeedback.textContent = '인증 확인에 실패했습니다.'
    }
})