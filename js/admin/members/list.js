// 관리자 · 회원 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
// 관리자 · 문의 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const search = document.querySelector('[data-action="search"]')
    const memberQuery = document.querySelector('#member-query')
    const memberStatus = document.querySelector('#member-state')
    const memberSort = document.querySelector('#admin-members-sort')
    const resetFilter = document.querySelector('[data-action="reset-filter"]')

    search.addEventListener('click',function(){
        // alert('검색눌림');

        let data = `&query=${encodeURIComponent(memberQuery.value)}`
         + `&status=${encodeURIComponent(memberStatus.value)}`
         + `&sort=${encodeURIComponent(memberSort.value)}`

        location.href = '/admin/members?membersPage=1' + data

    })

    resetFilter.addEventListener('click',function() {
        location.href = '/admin/members'
    })

    memberQuery.addEventListener('keydown', function(event) {
        if (event.key == 'Enter') {
            search.click()
        }
    })

})