// 관리자 · 게시판 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const searchPosts = document.querySelector('[data-action="search-posts"]')
    const searchReports = document.querySelector('[data-action="search-reports"]')
    const resetFilter = document.querySelector('[data-action="reset-filter"]')

    if (searchPosts != null) {
        const postQuery = document.querySelector('#admin-post-query')
        const postType = document.querySelector('#admin-post-type')
        const postStatus = document.querySelector('#admin-post-state')
        const postSort = document.querySelector('#admin-post-sort')

        searchPosts.addEventListener('click', function() {

            let data = `&query=${encodeURIComponent(postQuery.value)}`
                + `&boardType=${encodeURIComponent(postType.value)}`
                + `&status=${encodeURIComponent(postStatus.value)}`
                + `&sort=${encodeURIComponent(postSort.value)}`

            location.href = '/admin/boards?tab=posts&postsPage=1' + data
        })

        resetFilter.addEventListener('click', function() {
            location.href = '/admin/boards?tab=posts'

        })

        postQuery.addEventListener('keydown', function(event) {
            if (event.key == 'Enter') {
                searchPosts.click()
            }
        })

    }

    // 신고 관리 탭
    else if (searchReports != null) {

        const reportQuery = document.querySelector('#admin-report-query')
        const reportType = document.querySelector('#admin-report-type')
        const reportStatus = document.querySelector('#admin-report-state')
        const reportSort = document.querySelector('#admin-report-sort')

        searchReports.addEventListener('click', function() {

            let data = `&query=${encodeURIComponent(reportQuery.value)}`
                + `&boardType=${encodeURIComponent(reportType.value)}`
                + `&status=${encodeURIComponent(reportStatus.value)}`
                + `&sort=${encodeURIComponent(reportSort.value)}`

            location.href = '/admin/boards?tab=reports&reportsPage=1' + data

        })

        resetFilter.addEventListener('click', function() {

            location.href = '/admin/boards?tab=reports'

        })

        reportQuery.addEventListener('keydown', function(event) {

            if (event.key == 'Enter') {
                searchReports.click()
            }

        })

    }

})