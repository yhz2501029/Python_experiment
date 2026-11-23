import tkinter
from tkinter import messagebox
win = tkinter.Tk()
menu = tkinter.Menu(win)
def choose(fruit):
    messagebox.showinfo('提示', f'你选择的水果是：{fruit}')
for item in ["苹果","桃子","桔子","香蕉","西瓜","葡萄"]:
    menu.add_command(label=item,command=lambda x=item: choose(x))
win.geometry('500x300')
def mouse_pressed(event):
    label1.config(text=f'鼠标按下：{event.num} ')
def mouse_pressed3(event):
    label1.config(text=f'鼠标按下：{event.num} ')
    menu.post(event.x_root, event.y_root)
def mouse_moved(event):
    label1.config(text=f'鼠标移动：{event.x},{event.y}')
def key_pressed(event):
    label1.config(text='按键：' + event.keysym)
if __name__ == '__main__':
    label1 = tkinter.Label(win, width=30)
    label1.pack()
    win.bind('<Button-1>', mouse_pressed)
    win.bind('<Button-2>', mouse_pressed)
    win.bind('<Button-3>', mouse_pressed3)
    win.bind('<Motion>', mouse_moved)
    win.bind('<Key>', key_pressed)
    win.mainloop()
