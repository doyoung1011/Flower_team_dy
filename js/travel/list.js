// 여행지 목록 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const keyword = document.querySelector('#place-keyword')
    const region = document.querySelector('#region')
    const contentType = document.querySelector('#type')
    const searchBtn = document.querySelector('[data-action="search"]')
    const resetBtn = document.querySelector('[data-action="reset-filter"]')

    function searchTravelList() {

        const keywordValue = keyword.value.trim()
        const regionValue = region.value
        const contentTypeValue = contentType.value
        
        const params = `?keyword=${encodeURIComponent(keywordValue)}`
                + `&region=${encodeURIComponent(regionValue)}`
                + `&content_type=${encodeURIComponent(contentTypeValue)}`
                + `&page=1`

        location.href = '/travel/list' + params

    }

    searchBtn.addEventListener('click',function(){
        searchTravelList()
    })

    resetBtn.addEventListener('click',function(){
        location.href = '/travel/list'
    })

    keyword.addEventListener('keydown', function(e){
        if(e.key == 'Enter') {
            searchTravelList()
        }
    })

})