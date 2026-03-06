const socket = io();
let currentUser = null;

socket.emit('join',{username:username});

const usersList = document.getElementById("users");
const messages = document.getElementById("messages");
const msgInput = document.getElementById("msg");
const typingDiv = document.getElementById("typing");
const sendBtn = document.getElementById("send-btn");
const chatName = document.getElementById("chat-user-name");

// Select user to chat
usersList.addEventListener('click', e=>{
  let li = e.target.closest("li");
  if(li){
    currentUser = li.dataset.username;
    messages.innerHTML="";
    typingDiv.innerHTML="";
    chatName.innerText = currentUser;
    // Enable input only if user online
    let status = li.querySelector(".status").innerText;
    if(status=="Online"){ msgInput.disabled=false; sendBtn.disabled=false; }
    else{ msgInput.disabled=true; sendBtn.disabled=true; alert(currentUser+" is offline!"); }
  }
});

// Search
document.getElementById("search").addEventListener("input", async (e)=>{
  const res = await fetch("/search",{method:"POST",headers:{"Content-Type":"application/json"}, body:JSON.stringify({query:e.target.value})});
  const data = await res.json();
  usersList.innerHTML="";
  data.forEach(u=>{
    usersList.innerHTML+=`
    <li data-username="${u[0]}" class="user-item">
      <div class="avatar">${u[0][0].toUpperCase()}</div>
      <div class="user-info">
        <span class="username">${u[0]}</span>
        <span class="status ${u[1]?'online':'offline'}">${u[1]?'Online':'Offline'}</span>
      </div>
    </li>`;
  });
});

msgInput.addEventListener("input",()=>{
  if(currentUser) socket.emit("typing",{from:username,to:currentUser});
});

function send(){
  if(currentUser && msgInput.value){
    socket.emit("message",{from:username,to:currentUser,msg:msgInput.value});
    let div = document.createElement("div");
    div.classList.add("message","sent");
    div.innerHTML = msgInput.value + ' <span class="tick">✓</span>';
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    msgInput.value="";
  }
}

// Socket events
socket.on("message",(data)=>{
  if(currentUser==data.from){
    let div = document.createElement("div");
    div.classList.add("message","received");
    div.innerHTML = data.msg + ' <span class="tick">✓✓</span>';
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    socket.emit("seen",{to:data.from});
  }
});

socket.on("typing",(data)=>{
  if(currentUser==data.from) typingDiv.innerText = `${data.from} is typing...`;
  setTimeout(()=>{ typingDiv.innerText=""; },2000);
});

socket.on("seen",()=>{
  let ticks = document.querySelectorAll(".message.sent .tick");
  ticks.forEach(t=> t.style.color="blue");
});

socket.on("offline",(data)=>{
  alert(data.msg);
});