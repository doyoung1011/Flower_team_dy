// 관리자 문의 상세·답변 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const openAnswer = document.querySelector('[data-action="open-answer"]')
    const answerPanel = document.querySelector('#answer-input-panel')
    const adminAnswer = document.querySelector('#admin-answer')
    const sendAnswer = document.querySelector('[data-action="send-answer"]')
    const supportCode = document.querySelector('[data-action="support-code"]')

    if(openAnswer == null || answerPanel == null || adminAnswer == null ||
        sendAnswer == null || supportCode == null
    ){
        return
    }

    openAnswer.addEventListener('click',function(){
        answerPanel.toggleAttribute('hidden')
    })

    sendAnswer.addEventListener('click', function() {

        // 1. 기존 답변 내용 공백 검증 및 focus 유지
        if (adminAnswer.value.trim() == '') {
            alert('답변 내용을 입력해 주세요.')
            adminAnswer.focus()
            return
        }

        // 2. confirm() 활용
        // 답변 등록 후에는 수정할 수 없습니다. 답변을 등록하시겠습니까?
        // 취소 시 return
        if(!confirm('답변 등록 후에는 수정할 수 없습니다.\n답변을 등록하시겠습니까?')) {
            return
        }

        // 3. 기존 data 객체 생성
        const data = {
            'answer' : adminAnswer.value.trim(),
            'supportCode' : supportCode.value
        }

        // 4. 기존 버튼 문구 저장
        // 변수명 : originalText
        const originalText = sendAnswer.textContent

        // 5. sendAnswer 버튼 비활성화
        sendAnswer.disabled = true

        // 6. 버튼 문구를 '답변 등록 중...'으로 변경
        sendAnswer.textContent = '답변 등록 중...'

        // 7. 기존 fetch 요청 유지
        // POST /admin/support/answered
        fetch("/admin/support/answered", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){

            // 8. response.ok 검증
            // HTTP 오류인 경우 throw new Error()
            if(!response.ok) {
                throw new Error('올바르지 않은 응답입니다.')
            }

            return response.json()
        }).then(function(result){

            // 9. result가 success인 경우
            // result['msg'] alert
            // location.reload()
            if(result['result'] == 'success') {
                alert(result['msg'])
                location.reload()
            } else {
                // 10. result가 fail인 경우
                // result['msg'] alert
                alert(result['msg'])
            }
        }).catch(function(error){
            // 11. catch() 활용
            // console.error()
            // alert('답변 등록 중 오류가 발생했습니다. 다시 시도해주세요.')
            console.error(error)
            alert('답변 등록 중 오류가 발생했습니다. 다시 시도해주세요.')
        }).finally(function(){
            // 12. finally() 활용
            // sendAnswer 버튼 활성화
            // 기존 버튼 문구 복구
            sendAnswer.disabled = false
            sendAnswer.textContent = originalText

        })
    })
})