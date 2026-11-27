from tkinter import *
def change():
    t=float(c.get())
    f=t*1.8+32
    result=f"计算结果：{t} ℃={f} ℉"
    label.config(text=result)
window = Tk()
c=StringVar()
window.title("摄氏度转华氏度")
window.geometry("400x220")
entry = Entry(window,textvariable=c)
entry.place(x=100,y=50)
button=Button(window,command=change,text="进行转换")
button.place(x=150,y=100)
label=Label(window,text="计算结果")
label.place(x=100,y=150)
c.set("37.5")
window.mainloop()
