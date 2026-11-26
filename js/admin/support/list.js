// 관리자 · 문의 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const search = document.querySelector('[data-action="search"]')
    const ticketQuery = document.querySelector('#admin-ticket-query')
    const ticketStatus = document.querySelector('#ticket-status')
    const ticketSort = document.querySelector('#admin-support-sort')
    const resetFilter = document.querySelector('[data-action="reset-filter"]')

    search.addEventListener('click',function(){
        // alert('검색눌림');

        let data = `&query=${encodeURIComponent(ticketQuery.value)}`
         + `&status=${encodeURIComponent(ticketStatus.value)}`
         + `&sort=${encodeURIComponent(ticketSort.value)}`

        location.href = '/admin/support?ticketsPage=1' + data

    })

    resetFilter.addEventListener('click',function() {
        location.href = '/admin/support'
    })

    ticketQuery.addEventListener('keydown', function(event) {
        if (event.key == 'Enter') {
            search.click()
        }
    })

})