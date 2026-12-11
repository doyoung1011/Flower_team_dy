// 회원정보 수정 화면 이벤트 연결
const editForm = document.querySelector('#profile-edit-form')

if (editForm) {
    const nicknameInput = document.querySelector('#nickname')
    const nicknameFeedback = document.querySelector('#nickname-feedback')
    const emailInput = document.querySelector('#profile-email')
    const phoneInput = document.querySelector('#profile-phone')
    const passwordInput = document.querySelector('#profile-password')
    const passwordConfirmInput = document.querySelector('#profile-password-confirm')
    const verificationArea = document.querySelector('#edit-verification')
    const verificationFeedback = document.querySelector('#mypage-verification-feedback')
    const editFeedback = document.querySelector('#profile-edit-feedback')
    const codeInput = document.querySelector('#mypage-verification-code')
    const oldPhoneInput = document.querySelector('#mypage-phone')
    const oldEmailInput = document.querySelector('#mypage-email')
    const saveButton = document.querySelector('[data-action="save-profile"]')
    const nicknameColorInput = document.querySelector('#nickname-color')
    const nicknamePreview = document.querySelector('#nickname-preview')
    const randomColorButton = document.querySelector('#random-color')
    const rainbowColorButton = document.querySelector('#rainbow-color')

    const originalEmail = emailInput.defaultValue.trim().toLowerCase()
    const originalPhone = phoneInput.defaultValue.replace(/-/g, '')

    // 기존 휴대폰번호의 하이픈 제거
    phoneInput.value = originalPhone

    let verified = false
    let busy = false

    function selectedMethod() {
        return document.querySelector('input[name="verification_method"]:checked').value
    }

    function sensitiveChanged() {
        return emailInput.value.trim().toLowerCase() !== originalEmail
            || phoneInput.value.replace(/-/g, '') !== originalPhone
            || passwordInput.value !== ''
    }

    function resetVerification() {
        verified = false
        codeInput.value = ''
        verificationFeedback.textContent = ''
    }

    // 닉네임 색상 미리보기
    function updateNicknamePreview() {
        const nickname = nicknameInput.value.trim()
        const colors = JSON.parse(nicknameColorInput.value || '[]')

        nicknamePreview.textContent = ''

        let index = 0

        for (const character of nickname) {
            const span = document.createElement('span')

            span.textContent = character

            if (colors.length === 1) {
                span.style.color = colors[0]
            } else if (index < colors.length) {
                span.style.color = colors[index]
            }

            nicknamePreview.append(span)

            index++
        }

        if (colors.length === 1) {
            nicknameInput.style.color = colors[0]
        } else {
            nicknameInput.style.color = ''
        }
    }

    nicknameInput.addEventListener('input', () => {
        nicknameFeedback.textContent = ''
        nicknameInput.classList.remove('input-error')

        // 닉네임 변경 시 기존 색상 초기화
        nicknameColorInput.value = '[]'

        updateNicknamePreview()
    });

    // 중요 정보 변경 시 기존 인증 상태 초기화
    [emailInput, phoneInput, passwordInput].forEach((input) => {
        input.addEventListener('input', () => {

            // 휴대폰번호 입력 시 숫자 이외의 문자 제거
            if (input === phoneInput) {
                phoneInput.value = phoneInput.value.replace(/[^0-9]/g, '')
            }

            resetVerification()

            // 변경한 정보를 원래대로 되돌리면 인증 UI 숨기기
            if (!sensitiveChanged()) {
                verificationArea.hidden = true
                editFeedback.textContent = ''
            }
        })
    })

    document.querySelectorAll('input[name="verification_method"]').forEach((radio) => {
        radio.addEventListener('change', () => {
            codeInput.value = ''
            verificationFeedback.textContent = ''
        })
    })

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

    document.querySelector('[data-action="send-phone-code"]').addEventListener('click', async () => {
        resetVerification()

        try {
            const data = await postForm('/mypage/phone/send', { user_phone: oldPhoneInput.value })
            verificationFeedback.textContent = data.message
            if (data.success) {
                codeInput.value = data.code
            }
        } catch (error) {
            verificationFeedback.textContent = error.message
        }
    })

    document.querySelector('[data-action="send-email-code"]').addEventListener('click', async () => {
        resetVerification()

        try {
            const data = await postForm('/mypage/email/send', { user_email: oldEmailInput.value })
            verificationFeedback.textContent = data.message
        } catch (error) {
            verificationFeedback.textContent = error.message
        }
    })

    document.querySelector('[data-action="verify-mypage-code"]').addEventListener('click', async () => {
        const method = selectedMethod()
        const url = method === 'phone' ? '/mypage/phone/verify' : '/mypage/email/verify'
        const values = method === 'phone'
            ? { user_phone: oldPhoneInput.value, verification_code: codeInput.value }
            : { user_email: oldEmailInput.value, verification_code: codeInput.value }

        try {
            const data = await postForm(url, values)
            verified = data.success === true
            verificationFeedback.textContent = data.message
            if (verified) {
                editFeedback.textContent = '인증되었습니다. 회원정보 저장 버튼을 다시 눌러주세요.'
            }
        } catch (error) {
            verified = false
            verificationFeedback.textContent = error.message
        }
    })

    editForm.addEventListener('submit', async (event) => {
        event.preventDefault()

        if (busy) {
            return
        }
        editFeedback.textContent = ''

        nicknameFeedback.textContent = ''
        nicknameInput.classList.remove('input-error')

        // 닉네임 공백 검사
        if (/\s/.test(nicknameInput.value.trim())) {
            nicknameFeedback.textContent = '닉네임에는 공백을 사용할 수 없습니다.'
            nicknameInput.classList.add('input-error')
            nicknameInput.focus()
            return
        }

        // 비밀번호 검사
        if (passwordInput.value !== passwordConfirmInput.value) {
            editFeedback.textContent = '새 비밀번호가 일치하지 않습니다.'
            return
        }

        if (sensitiveChanged() && !verified) {
            verificationArea.hidden = false
            editFeedback.textContent = '중요 정보 변경은 본인 인증 후 저장할 수 있습니다.'
            return
        }

        busy = true
        saveButton.disabled = true

        try {
            const formData = new FormData(editForm)

            // 휴대폰번호 검증 및 DB 저장 형식 변환
            const phone = phoneInput.value.replace(/[^0-9]/g, '')

            if (phone) {
                const formattedPhone =
                    phone.slice(0, 3) + '-' +
                    phone.slice(3, 7) + '-' +
                    phone.slice(7, 11)

                formData.set('profile_phone', formattedPhone)
            }

            const response = await fetch('/mypage/edit', {
                method: 'POST',
                body: formData
            })

            const data = await response.json()

            if (data.success === true) {
                window.location.href = data.redirect || '/mypage'
            } else {
                editFeedback.textContent = data.message || '회원정보를 저장하지 못했습니다.'
                
                if (data.verification_required === true) {
                    verified = false
                    verificationArea.hidden = false
                }
            }
        } catch (error) {
            editFeedback.textContent = '저장 요청에 실패했습니다. 라우터의 JSON 응답 처리를 확인해주세요.'
        } finally {
            busy = false
            saveButton.disabled = false
        }
    })

    // 회원 탈퇴 화면 요소
    const withdrawForm = document.querySelector('#withdraw-form')
    const withdrawPassword = document.querySelector('#withdraw-password')
    const withdrawFeedback = document.querySelector('#withdraw-feedback')
    const withdrawButton = document.querySelector('#withdraw-button')

    // 회원 탈퇴 요청
    if (withdrawForm) {
        withdrawForm.addEventListener('submit', async (event) => {
            event.preventDefault()

            withdrawFeedback.textContent = ''

            // 회원 탈퇴 최종 확인
            if (!confirm('정말 회원 탈퇴를 진행하시겠습니까?')) {
                return
            }

            withdrawButton.disabled = true

            try {
                const data = await postForm('/mypage/withdraw', {
                    password: withdrawPassword.value
                })

                if (data.success === true) {
                    alert(data.message)
                    window.location.href = data.redirect || '/'
                } else {
                    withdrawFeedback.textContent = data.message
                }

            } catch (error) {
                withdrawFeedback.textContent = error.message
            } finally {
                withdrawButton.disabled = false
            }
        })
    }

    // 랜덤 닉네임 생성 버튼
    const randomNicknameButton = document.querySelector('#random-nickname')

    if (randomNicknameButton) {
        randomNicknameButton.addEventListener('click', async () => {

            randomNicknameButton.disabled = true

            try {
                const data = await postForm('/mypage/nickname/random', {})

                if (data.success) {
                    nicknameInput.value = data.nickname
                    nicknameFeedback.textContent = ''

                    nicknameColorInput.value = '[]'

                    updateNicknamePreview()
                } else {
                    nicknameFeedback.textContent = data.message
                }

            } catch (error) {
                nicknameFeedback.textContent = error.message
            } finally {
                randomNicknameButton.disabled = false
            }
        })
    }

    // 닉네임 색상 생성 요청
    async function generateNicknameColor(colorType) {

        const nickname = nicknameInput.value.trim()

        if (!nickname) {
            nicknameFeedback.textContent = '닉네임을 입력해주세요.'
            return
        }

        randomColorButton.disabled = true
        rainbowColorButton.disabled = true

        try {
            const data = await postForm('/mypage/nickname/color', {
                nickname: nickname,
                color_type: colorType
            })

            if (data.success) {

                // 요청 도중 닉네임이 변경된 경우 적용하지 않음
                if (nicknameInput.value.trim() !== nickname) {
                    return
                }

                nicknameColorInput.value = JSON.stringify(data.colors)

                nicknameFeedback.textContent = ''

                updateNicknamePreview()

            } else {
                nicknameFeedback.textContent = data.message
            }

        } catch (error) {
            nicknameFeedback.textContent = error.message

        } finally {
            randomColorButton.disabled = false
            rainbowColorButton.disabled = false
        }
    }

    // 랜덤 색상 버튼
    randomColorButton.addEventListener('click', () => {
        generateNicknameColor('random')
    })

    // 무지개 색상 버튼
    rainbowColorButton.addEventListener('click', () => {
        generateNicknameColor('rainbow')
    })

    // 기존에 저장된 닉네임 색상 표시
    updateNicknamePreview()
}

