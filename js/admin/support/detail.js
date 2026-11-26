// 관리자 문의 상세·답변 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const openAnswer = document.querySelector('[data-action="open-answer"]')
    const answerPanel = document.querySelector('#answer-input-panel')

    openAnswer.addEventListener('click',function(){
        answerPanel.toggleAttribute('hidden')
    })

    const adminAnswer = document.querySelector('#admin-answer')
    const sendAnswer = document.querySelector('[data-action="send-answer"]')
    const supportCode = document.querySelector('[data-action="support-code"]')

    sendAnswer.addEventListener('click', function() {

        if (adminAnswer.value.trim() == '') {
            alert('답변 내용을 입력해 주세요.')
            adminAnswer.focus()
            return
        }

        const data = {
            'answer' : adminAnswer.value.trim(),
            'supportCode' : supportCode.value
        }

        fetch("/admin/support/answered", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            console.log(result)

            if(result['result'] == 'success') {
                alert('답변 등록이 정상적으로 완료되었습니다.')
                location.reload()
            }
        })
    })
})