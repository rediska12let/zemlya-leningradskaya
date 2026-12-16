import app,timeit,statistics
args=(1,'Выборгский замок','Учебный пример',False)
app.card(*args)
for f in [app.card.__wrapped__,app.card]:
    times=timeit.repeat(lambda:f(*args),number=100000,repeat=5)
    print(round(statistics.median(times)*1000,2),'ms per 100000')
