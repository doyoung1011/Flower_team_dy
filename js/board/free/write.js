// // 게시글 작성 화면 이벤트 연결 예정
// // 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
// // 임시 저장 값 보내기 
// document.addEventListener('DOMContentLoaded', function () {
//     console.log('문 열어 민지 십련아');

//     const postTitle = document.querySelector('#post-title')
//     const postContent = document.querySelector('#post-content')
//     const visibility = document.querySelector('#visibility') // 공개 여부

//     const saveDraft=document.querySelector('[data-action="save-draft"]')

//     saveDraft.addEventListener('click',function(){
//         console.log('saveDraft 띵동 계십니까 십련아');
//         const data={
//             'board_title':postTitle.value,
//             'board_content':postContent.value,
//             'board_private':visibility.value
//         }
//         fetch('/draft',
//             {
//                 method:'POST',
//                 headers:{
//                     'Content-type' : 'application/json'
//                 },
//                 body:JSON.stringify(data)
//             }
//         ).then(function(response){
//             return response.json()
//         }).then(function(result){
//             if(result['result']=='success')
//             {
//                 alert('임시 저장에 성공했습니다!')
//             }
//             location.href='/board/free'
//         })
//     })




// })