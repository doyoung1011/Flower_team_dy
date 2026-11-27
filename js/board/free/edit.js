// // 자유게시판 게시글 수정 화면 이벤트 연결 예정
// // 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
// document.addEventListener('DOMContentLoaded',function(){

//     const postTitle = document.querySelector('#post-title')
//     const postContent = document.querySelector('#post-content')
//     const postSave = document.querySelector('[data-action="post-save"]')

//     postSave.addEventListener('click', function(){

//         const data = {
//             'postTitle' : postTitle.value,
//             'postContent' :postContent.value
//         }

//         fetch('/board/free/edit/done', {
//             method: 'POST',
//             headers : {
//                 'Content-type' : 'application/json'
//             },
//             body : JSON.stringify(data)
//         }).then(function(response){
//             return response.json()
//         }).then(function(result){
            
//             if(result['result'] == 'success'){
//                 alert('변경에 성공했습니다.')
//             }

//         })

//     })

// })