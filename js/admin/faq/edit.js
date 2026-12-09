// 관리자 FAQ 수정 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const saveFaq = document.querySelector('[data-action="save-faq"]')
    const faqCode = document.querySelector('[data-action="faq-code"]')

    const faqTitle = document.querySelector('#faq-title')
    const faqAnswer = document.querySelector('#faq-answer')

    saveFaq.addEventListener('click',function(){
        // 1. 기존 제목 및 답변 공백 검증 유지
        // 비어 있는 입력 요소에 focus() 추가
        if(faqTitle.value.trim() == '') {
            alert('제목을 입력해주세요.')
            faqTitle.focus()
            return
        }

        if(faqAnswer.value.trim() == '') {
            alert('답변을 입력해주세요.')
            faqAnswer.focus()
            return
        }

        // 2. 기존 data 객체 유지
        // faqCode : faqCode.value
        // faqTitle, faqAnswer에 trim() 적용
        const data = {
            'faqCode' : faqCode.value,
            'faqTitle' : faqTitle.value.trim(),
            'faqAnswer' : faqAnswer.value.trim()
        }

        // 3. 기존 버튼 문구 저장
        const originalText = saveFaq.textContent

        // 4. saveFaq 버튼 비활성화
        saveFaq.disabled = true

        // 5. 버튼 문구를 'FAQ 수정 중...'으로 변경
        saveFaq.textContent = 'FAQ 수정 중...'

        // 6. 기존 fetch() 유지
        // POST /admin/faq/edit/done
        fetch('/admin/faq/edit/done', {
            method: 'POST',
            headers : {
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            // 7. response.ok 검증

            if(!response.ok){
                throw new Error()
            }

            return response.json()
        }).then(function(result){

            // 8. success인 경우
                // alert(result['msg'])
                // location.reload()
            if(result['result'] == 'success'){
                alert(result['msg'])
                location.reload()
            } else {
        
                // 9. fail인 경우
                    // alert(result['msg'])
                alert(result['msg'])
            }

        }).catch(function(error){
            // 10. catch() 활용
                // console.error(error)
                // alert('FAQ 수정 중 오류가 발생했습니다. 다시 시도해주세요.')
            console.error(error)
            alert('FAQ 수정 중 오류가 발생했습니다. 다시 시도해주세요.')
        }).finally(function(){
            // 11. finally() 활용
                // 버튼 활성화 및 문구 복구
            saveFaq.disabled = false
            saveFaq.textContent = originalText
        })
    })

})
