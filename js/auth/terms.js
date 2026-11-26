// 회원가입 · 약관 동의 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.

const allTerms = document.querySelector('#all-terms')
const serviceTerms = document.querySelector('#service-terms')
const privacyTerms = document.querySelector('#privacy-terms')
const termsNext = document.querySelector('#terms-next')

if(allTerms && serviceTerms && privacyTerms && termsNext){
    const syncAllTerms = () => {
        allTerms.checked = serviceTerms.checked && privacyTerms.checked
        sessionStorage.removeItem('flower_signup_terms')
    }

    allTerms.addEventListener('change', () => {
        serviceTerms.checked = allTerms.checked
        privacyTerms.checked = allTerms.checked
        sessionStorage.removeItem('flower_signup_terms')
    })

    serviceTerms.addEventListener('change', syncAllTerms)
    privacyTerms.addEventListener('change', syncAllTerms)

    termsNext.addEventListener('click', (event) => {
        if(!serviceTerms.checked || !privacyTerms.checked){
            event.preventDefault()
            alert('필수 약관에 모두 동의해주세요.')
            return
        }
        sessionStorage.setItem('flower_signup_terms', 'accepted')
    })
}