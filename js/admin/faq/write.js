// 관리자 FAQ 등록 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const saveFaq = document.querySelector('[data-action="save-faq"]')
    const faqTitle = document.querySelector('#faq-title')
    const faqAnswer = document.querySelector('#faq-answer')

    saveFaq.addEventListener('click',function(){

        if(faqTitle.value.trim() == '' || faqAnswer.value.trim() == '') {
            alert('제목과 답변을 입력해주세요.')
            return
        }

        const data = {
            'faqTitle' : faqTitle.value,
            'faqAnswer' : faqAnswer.value
        }

        fetch('/admin/faq/write/insert', {
            method: 'POST',
            headers : {
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('FAQ 등록이 완료되었습니다.')
                location.href = '/admin/faq'
            }

        })

    })

})