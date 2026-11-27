// 관리자 · 여행지 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
// 관리자 · FAQ 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const searchBtn = document.querySelector('[data-action="search"]')
    const resetBtn = document.querySelector('[data-action="reset-filter"]')

    const placeQuery = document.querySelector('#admin-place-query')
    const placeStatus = document.querySelector('#place-visibility')
    const placeSort = document.querySelector('#admin-travel-sort')

    searchBtn.addEventListener('click', function() {

        let data = `&query=${encodeURIComponent(placeQuery.value)}`
            + `&status=${encodeURIComponent(placeStatus.value)}`
            + `&sort=${encodeURIComponent(placeSort.value)}`

        location.href = '/admin/travel?placesPage=1' + data
    })

    resetBtn.addEventListener('click', function() {
        location.href = '/admin/travel'

    })

    placeQuery.addEventListener('keydown', function(event) {
        if (event.key == 'Enter') {
            searchBtn.click()
        }
    })


    


})