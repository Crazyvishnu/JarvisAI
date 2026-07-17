import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import Chat from "../components/Chat";
import InputBar from "../components/InputBar";
import Navbar from "../components/Navbar";

export default function ChatPage(){

return(

<div className="app">

<Sidebar/>

<div className="main">

<Navbar/>

<Header/>

<Chat/>

<InputBar/>

</div>

</div>

)

}