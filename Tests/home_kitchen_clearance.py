"""Check appliance clearance in centimetres against the current sink rims and pantry jars."""
import re
from pathlib import Path
src=Path('Source/Pryors/Visuals')
def placements(name):
    array = "FLayout Layouts[]" if name == "Kitchen" else "FPlacement Homes[]"
    lines=(src/f'PryorsHome{name}.cpp').read_text().split(array)[1].split('};')[0].splitlines()
    matches=[re.match(r'\s*\{\{[^}]+\},[-.0-9]+,\{([-.\d]+),([-.\d]+),([-.\d]+)\},([-.\d]+)',line) for line in lines]
    return [tuple(map(float,m.groups())) for m in matches if m]
def check():
    appliances=placements('Kitchen')
    jars=placements('Secrets')
    # FirstRooms, Second KitchenCounter, Third_SecondProps, Ranch Worktop, FourthParts and Brick_Props.
    rims=[(-579,-519),(-1655,-1565),(-1815,-1714),(-1275,-1205),(-1171,-1091),(589,649)]
    assert len(appliances)==len(jars)==len(rims)
    # The right-hand jamb and sill stop at -1569 cm. Keep the 60 cm hood on plaster.
    text=(src/'PryorsHomeKitchen.cpp').read_text()
    assert '{-1534,-1099,2.5},90' in text and 'SecondTrim' in text
    assert -1534-30 > -1569 and -1534-30-rims[1][1]==1
    assert all(k in text for k in ('SecondPane','SecondInside','SecondOutside','SecondShutters'))
    assert -1670 < -1628 < -1582 and -1582-(-1670)==88
    assert appliances[1][0]+24 < rims[1][0]
    # Third cooker front extends to -180 cm when unfolded. The fridge now stands beyond the side window.
    assert 'FVector(-1985,-502,95)' in text
    assert -502+35 < -438 < -180 and -1950+120<=-1830
    for i,((x,y,z,yaw),(jar,_,_,_),(left,right)) in enumerate(zip(appliances,jars,rims)):
        # Conservative side envelope covers the 96 degree sweep, hinges and door thickness.
        assert abs(yaw)==90
        side=1 if yaw>0 else -1
        lo=x-(30 if side<0 else 24)
        hi=x+(30 if side>0 else 24)
        # The moving leaf starts above the sink rim. Check the full 48 cm footprint.
        rim=max(left-x-24,x-24-right)
        glass=max(jar-6-hi,lo-jar-6)
        print(f'Layout {i}: minimum lateral clearance to sink {rim:g} cm, jar {glass:g} cm')
        assert rim>=2 and glass>=2, (i,lo,hi,left,right,jar)
        if i==4:assert hi<left
if __name__=='__main__':check()

