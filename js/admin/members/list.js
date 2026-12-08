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