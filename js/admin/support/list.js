document.addEventListener('DOMContentLoaded', function() {

    const search = document.querySelector('[data-action="search"]')
    const ticketQuery = document.querySelector('#admin-ticket-query')
    const ticketStatus = document.querySelector('#ticket-status')
    const ticketSort = document.querySelector('#admin-support-sort')
    const resetFilter = document.querySelector('[data-action="reset-filter"]')

    search.addEventListener('click',function(){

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