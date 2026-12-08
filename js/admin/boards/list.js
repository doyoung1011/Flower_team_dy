// 관리자 게시글 및 신고 관리 목록 화면 이벤트 처리
// 검색, 필터 초기화, 게시글 공개·비공개·삭제 API 요청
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

        const hidePost = document.querySelector('[data-action="hide-post"]')
        const unhidePost = document.querySelector('[data-action="unhide-post"]')
        const deletePost = document.querySelector('[data-action="delete-post"]')

        hidePost.addEventListener('click', function(){

            const checkBoxs = document.querySelectorAll('input[name="board_codes"]:checked')

            if(checkBoxs.length == 0){
                alert('게시글을 선택해 주세요.')
                return
            }

            if(confirm('선택한 게시글을 비공개 처리하시겠습니까?') == false){
                return
            }

            const boardCodes = []

            for(let i = 0; i < checkBoxs.length; i++){
                boardCodes.push(Number(checkBoxs[i].value))
            }

            const data = {
                'boardCodes': boardCodes
            }

            hidePost.disabled = true
            unhidePost.disabled = true
            deletePost.disabled = true

            fetch('/admin/boards/posts/update', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)

            }).then(function(response){

                if(!response.ok) {
                    if (response.status == 422) {
                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error('HTTP 오류 : ' + response.status)
                }

                return response.json()

            }).then(function(result){

                if(result['result'] == 'success'){
                    alert('선택한 게시글이 비공개 처리되었습니다.')
                    location.reload()
                }else{
                    alert(result['msg'])
                }

            }).catch(function(error){
                console.error(error)
                alert('게시글 비공개 처리 중 오류가 발생했습니다. 다시 시도해주세요.')
            }).finally(function(){
                hidePost.disabled = false
                unhidePost.disabled = false
                deletePost.disabled = false
            })

        })

        unhidePost.addEventListener('click', function(){

            const checkBoxs = document.querySelectorAll('input[name="board_codes"]:checked')

            if(checkBoxs.length == 0){
                alert('게시글을 선택해 주세요.')
                return
            }

            if(confirm('선택한 게시글을 공개 처리하시겠습니까?') == false){
                return
            }

            const boardCodes = []

            for(let i = 0; i < checkBoxs.length; i++){
                boardCodes.push(Number(checkBoxs[i].value))
            }

            const data = {
                'boardCodes': boardCodes
            }

            hidePost.disabled = true
            unhidePost.disabled = true
            deletePost.disabled = true

            fetch('/admin/boards/posts/unhide', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)

            }).then(function(response){

                if(!response.ok) {
                    if (response.status == 422) {
                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error('HTTP 오류 : ' + response.status)
                }

                return response.json()

            }).then(function(result){

                if(result['result'] == 'success'){
                    alert('선택한 게시글이 공개 처리되었습니다.')
                    location.reload()
                }else{
                    alert(result['msg'])
                }

            }).catch(function(error){
                console.error(error)
                alert('게시글 공개 처리 중 오류가 발생했습니다. 다시 시도해주세요.')
            }).finally(function(){
                hidePost.disabled = false
                unhidePost.disabled = false
                deletePost.disabled = false
            })

        })
        
        

        deletePost.addEventListener('click', function(){

            const checkBoxs = document.querySelectorAll('input[name="board_codes"]:checked')

            if(checkBoxs.length == 0){
                alert('게시글을 선택해 주세요.')
                return
            }

            if(confirm('선택한 게시글을 삭제하시겠습니까?') == false){
                return
            }

            const boardCodes = []

            for(let i = 0; i < checkBoxs.length; i++){
                boardCodes.push(Number(checkBoxs[i].value))
            }

            const data = {
                'boardCodes': boardCodes
            }

            hidePost.disabled = true
            unhidePost.disabled = true
            deletePost.disabled = true

            fetch('/admin/boards/posts/delete', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)

            }).then(function(response){

                if(!response.ok) {
                    if (response.status == 422) {
                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error('HTTP 오류 : ' + response.status)
                }

                return response.json()

            }).then(function(result){

                if(result['result'] == 'success'){
                    alert('선택한 게시글이 삭제 처리되었습니다.')
                    location.reload()
                }else{
                    alert(result['msg'])
                }

            }).catch(function(error){
                console.error(error)
                alert('게시글 삭제 처리 중 오류가 발생했습니다. 다시 시도해주세요.')
            }).finally(function(){
                hidePost.disabled = false
                unhidePost.disabled = false
                deletePost.disabled = false
            })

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