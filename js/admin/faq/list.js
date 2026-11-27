// 관리자 · FAQ 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const searchBtn = document.querySelector('[data-action="search"]')
    const resetBtn = document.querySelector('[data-action="reset-filter"]')

    const faqQuery = document.querySelector('#admin-faq-query')
    const faqSort = document.querySelector('#admin-faq-sort')

    searchBtn.addEventListener('click', function() {

        let data = `&query=${encodeURIComponent(faqQuery.value)}`
            + `&sort=${encodeURIComponent(faqSort.value)}`

        location.href = '/admin/faq?faqsPage=1' + data
    })

    resetBtn.addEventListener('click', function() {
        location.href = '/admin/faq'

    })

    faqQuery.addEventListener('keydown', function(event) {
        if (event.key == 'Enter') {
            searchBtn.click()
        }
    })

    const faqs = document.querySelectorAll('[data-action="delete-faq"]')

    faqs.forEach(function(event){
        event.addEventListener('click', function(){
            console.log(event)
            console.log(event.dataset.faqId)

            if(confirm('해당 FAQ를 삭제하시겠습니까?') == false) {
                return
            }

            const data = {
                'faqCode' : event.dataset.faqId
            }

            fetch('/admin/faq/delete', {
                method: 'POST',
                headers : {
                    'Contene-type' : 'application/json'
                },
                body : JSON.stringify(data)
            }).then(function(response){
                return response.json()
            }).then(function(result){

                if(result['result'] == 'success'){
                    alert('FAQ 삭제가 완료되었습니다.')
                    location.reload()
                }
                
            })

        })

    })


})