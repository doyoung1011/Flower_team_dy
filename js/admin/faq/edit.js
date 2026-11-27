// 관리자 FAQ 수정 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const saveFaq = document.querySelector('[data-action="save-faq"]')
    const faqCode = document.querySelector('[data-action="faq-code"]')

    const faqTitle = document.querySelector('#faq-title')
    const faqAnswer = document.querySelector('#faq-answer')

    saveFaq.addEventListener('click',function(){
        // console.log(faqCode.value)

        if(faqTitle.value.trim() == '' || faqAnswer.value.trim() == '') {
            alert('수정 할 제목과 답변을 입력해주세요.')
            return
        }

        const data = {
            'faqCode' : faqCode.value,
            'faqTitle' : faqTitle.value,
            'faqAnswer' : faqAnswer.value
        }

        fetch('/admin/faq/edit/done', {
            method: 'POST',
            headers : {
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('FAQ 수정이 완료되었습니다.')
                location.reload()
            }

        })
    })

})
