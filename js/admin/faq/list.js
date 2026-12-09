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
            // 1. 기존 console.log 두 개 제거

            // 2. 기존 confirm() 유지 및 문구 변경
            // 삭제된 FAQ는 복구할 수 없습니다.
            // 해당 FAQ를 삭제하시겠습니까?
            if(!confirm('삭제된 FAQ는 복구할 수 없습니다.\n해당 FAQ를 삭제하시겠습니까?')) {
                return
            }

            // 3. 기존 data 객체 유지
            // faqCode : event.dataset.faqId
            const data = {
                'faqCode' : event.dataset.faqId
            }

            // 4. 기존 버튼 문구 저장
            // 변수명 : originalText
            const originalText = event.textContent

            // 5. event.disabled = true
            event.disabled = true

            // 6. 버튼 문구를 '삭제 처리 중...'으로 변경
            event.textContent = '삭제 처리 중...'

            // 7. 기존 fetch() 유지
            // POST /admin/faq/delete
            fetch('/admin/faq/delete', {
                method: 'POST',
                headers : {
                    'Content-type' : 'application/json'
                },
                body : JSON.stringify(data)
            }).then(function(response){
                // 8. response.ok 검증
                // 실패 시 throw new Error()

                if(!response.ok) {
                    throw new Error()
                }

                return response.json()
            }).then(function(result){

                // 9. success인 경우
                    // alert(result['msg'])
                    // location.reload()
                if(result['result'] == 'success'){
                    alert(result['msg'])
                    location.reload()
                } else {
                    // 10. fail인 경우
                        // alert(result['msg'])
                    alert(result['msg'])
                }
            }).catch(function(error){
                // 11. catch() 활용
                    // console.error(error)
                    // alert('FAQ 삭제 중 오류가 발생했습니다. 다시 시도해주세요.')
                console.error(error)
                alert('FAQ 삭제 중 오류가 발생했습니다. 다시 시도해주세요.')
            }).finally(function(){

                // 12. finally() 활용
                    // event.disabled = false
                    // 기존 버튼 문구 복구
                    event.disabled = false
                    event.textContent = originalText
            })
        })

    })


})