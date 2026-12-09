// 관리자 FAQ 상세 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const deleteFaq = document.querySelector('[data-action="delete-faq"]')

    // 1. deleteFaq가 null인 경우 return
    if(deleteFaq == null) {
        return
    }

    // 2. deleteFaq 클릭 이벤트 등록
    deleteFaq.addEventListener('click', function(){
        // 3. confirm() 활용
        if(!confirm('삭제된 FAQ는 복구할 수 없습니다.\n해당 FAQ를 삭제하시겠습니까?')) {
            return
        }

        // 4. data 객체 생성
        // faqCode : deleteFaq.dataset.faqId
        const data = {
            'faqCode' : deleteFaq.dataset.faqId
        }
    
        // 5. 기존 버튼 문구 저장
        const originalText = deleteFaq.textContent
    
        // 6. 버튼 비활성화 및 문구 변경
        deleteFaq.disabled = true
        deleteFaq.textContent = '삭제 처리 중...'
    
        // 7. fetch() 활용
        // POST /admin/faq/delete
        fetch('/admin/faq/delete', {
            method: 'POST',
            headers :{
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response) {
            // 8. response.ok 검증
            if(!response.ok) {
                throw new Error()
            }

            return response.json()
        }).then(function(result){
            // 9. success인 경우
            // alert(result['msg'])
            // location.href = '/admin/faq'
            if(result['result'] == 'success') {
                alert(result['msg'])
                location.href = '/admin/faq'
            } else {
                // 10. fail인 경우
                // alert(result['msg'])
                alert(result['msg'])
            }
        }).catch(function(error) {
            // 11. catch() 처리
            console.error(error)
            alert('FAQ 삭제 중 오류가 발생했습니다. 다시 시도해주세요.')
        }).finally(function(){
            // 12. finally() 버튼 상태 복구
            deleteFaq.disabled = false
            deleteFaq.textContent = originalText
        })
    })


})