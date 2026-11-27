import tkinter as tk
from tkinter import messagebox
def PreviousRecord():
    global recordID
    if recordID == 0:
        messagebox.showinfo('系统提示：', '这是第一条记录！')
    else:
        recordID -= 1
        entmonthIDVar.set(salesDataList[recordID][0])
        entthingsVar.set(salesDataList[recordID][1])
        entmoneyVar.set(salesDataList[recordID][2])
        qualityVar.set(f"当前为第{recordID + 1}条，一共有{len(salesDataList)}条数据")
def NextRecord():
    global recordID
    if recordID == len(salesDataList)-1:
        messagebox.showinfo('系统提示：', '这是最后一条记录！')
    else:
        recordID += 1
        entmonthIDVar.set(salesDataList[recordID][0])
        entthingsVar.set(salesDataList[recordID][1])
        entmoneyVar.set(salesDataList[recordID][2])
        qualityVar.set(f"当前为第{recordID + 1}条，一共有{len(salesDataList)}条数据")
with open('salesdata.txt', encoding = 'ANSI') as f:
    f.readline()
    scoreData = f.readlines()
salesDataList = [sc.replace('\n','').split('|') for sc in scoreData]
print(salesDataList)
recordID = 0
py = tk.Tk()
py.geometry("300x200")
py.title("课程分数查看窗口")
monthID = tk.Label(py, text = "月份：")
monthID.grid(row = 0, column = 0, sticky = tk.W)
entmonthIDVar = tk.StringVar()
entmonthID = tk.Entry(py, textvariable = entmonthIDVar)
entmonthID.grid(row = 0, column = 1, sticky = tk.E)
things= tk.Label(py, text = "商品：")
things.grid(row = 1, column = 0, sticky = tk.W)
entthingsVar = tk.StringVar()
entthings = tk.Entry(py, textvariable = entthingsVar)
entthings.grid(row = 1, column = 1,sticky = tk.E)
money = tk.Label(py, text = "销售额：")
money.grid(row = 2, column = 0,sticky = tk.W)
entmoneyVar = tk.StringVar()
entmoney = tk.Entry(py, textvariable = entmoneyVar)
entmoney.grid(row = 2, column = 1, sticky = tk.E)
btnPrevious = tk.Button(py, text="上一条", command=PreviousRecord).grid(row = 3, column =0,sticky = tk.E)
btnNext = tk.Button(py, text="下一条", command=NextRecord).grid(row = 3, column =1,sticky = tk.E)
qualityVar = tk.StringVar()
quality = tk.Label(py, textvariable = qualityVar)
quality.grid(row = 4, column = 1, rowspan=2, sticky = tk.W)
entmonthIDVar.set(salesDataList[recordID][0])
entthingsVar.set(salesDataList[recordID][1])
entmoneyVar.set(salesDataList[recordID][2])
qualityVar.set(f"当前为第{recordID+1}条，一共有{len(salesDataList)}条数据")
py.mainloop()