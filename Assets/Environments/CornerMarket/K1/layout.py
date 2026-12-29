def displays():
    for x in range(-1000,1001,200):
        yield 'Cooler',x,-805,90
    for sign in (-1,1):
        for y in (-540,-340,-140,60):
            yield 'Cooler',sign*1215,y,180 if sign>0 else 0
        for y in (-305,-105,95):
            for dx,a in ((-28,180),(28,0)):
                yield 'Bay',sign*408+dx,y,a
        for x in (500,1000):
            yield 'Window',x*sign,818,-90
        yield 'Fruit',sign*500,940,90
    for x in (460,880):
        yield 'Fruit',x,505,90
        yield 'Fruit',x,423,-90

def equipment():
    for x in (-415,-815):
        yield 'Counter',x,480,4,-180
        yield 'CashRegister',x,520,109,-180
    yield 'ATM',-1215,480,4,0
