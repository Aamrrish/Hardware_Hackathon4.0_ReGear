"""CAD-based, accelerated simulator animations. Never sent to the controller."""
from math import asin, atan2, degrees, sqrt

LABELS = {
    'take_driver': 'Take screwdriver', 'take_gripper': 'Take gripper',
    'drop_tool': 'Drop tool at dock', 'adjust_jig': 'Align BO motor',
    'restore_jig': 'Restore original fixture',
    'screw_a': 'Screw A in', 'screw_b': 'Screw B in',
    'unscrew_a': 'Unscrew A', 'unscrew_b': 'Unscrew B',
    'drop_screw': 'Drop screw in tray', 'pick_cover': 'Pick up top cover',
    'drop_cover': 'Place cover on pad', 'replace_cover': 'Replace top cover',
    'auto_repair': 'Repair BO motor',
    'remove_gear': 'Extract damaged gear', 'park_gear': 'Store damaged gear',
    'take_gear': 'Collect donor gear', 'install_gear': 'Fit donor gear',
    'auto_strip': 'Disassemble BO motor', 'auto_build': 'Reassemble BO motor',
}
# CAD in mm, Y up. P09 receiver centre at Y119 mounted, Y85 parked.
LINK, OFFSET, TIP, HEAD = 170., 4., 59., 43.2
HALF_SPACING, ORIGINAL_X = 6., 152.
RADIUS = OFFSET + sqrt(LINK**2 - (HEAD-TIP)**2)
SHIFT = sqrt(RADIUS**2 - HALF_SPACING**2) - ORIGINAL_X
ANGLE = degrees(atan2(HALF_SPACING, ORIGINAL_X + SHIFT))
RISE = 4.8  # Four illustrative turns, not measured thread dimensions.
TRAY = (-8, -11)
PAD = -23
EXTRA = ('places','lid','grip','turns','fall','worn','donor','wide')
AXES = ('yawSteps', 'liftUs', 'spinSteps')

def yaw(angle):
    return round(angle * 16384 / 360)

def lift(dy):
    return 1500 + round(degrees(asin(dy / LINK)) / .05)

POSE = (*AXES, 'tool','shift','screws',*EXTRA)


def plan(op, state):
    """Compile a complete, bounded sequence before executing any segment."""
    frames = [{k:state[k] for k in POSE} | {'ms':0}]
    step = 0
    repair = op == "auto_repair"

    def run(action):
        nonlocal step
        step += 1
        start = frames[-1]
        tool, lid = start['tool'], start['lid']
        places, screws = start['places'].copy(), start['screws'].copy()
        held = places.index('bit') if 'bit' in places else None
        title = LABELS[action]
        if action == 'drop_screw' and held is not None:
            title = 'Drop screw ' + 'AB'[held] + ' in tray'

        def add(ms, phase, **changes):
            frames.append({**frames[-1], **changes, 'ms':ms, 'phase':phase,
                           'action':action,'step':step,'title':title})

        if start['worn']=='held' and action!='park_gear':
            raise ValueError('Park the worn gear first.')
        if start['donor']=='held' and action!='install_gear':
            raise ValueError('Fit the donor gear first.')
        if held is not None and action not in ('drop_screw','screw_'+'ab'[held]):
            raise ValueError('Drop the screw into the tray first.')
        if lid=='held' and action not in ('drop_cover','replace_cover'):
            raise ValueError('Place the cover first.')
        if action in ('adjust_jig','restore_jig'):
            shift = SHIFT if action=='adjust_jig' else 0
            if start['shift']==shift or places!=['case','case'] or lid!='case':
                raise ValueError('Only reposition an assembled motor.')
            add(420,'Raise arm',liftUs=1740)
            add(600,'Position fixture',shift=shift,yawSteps=0)
            add(350,'Return to level',liftUs=1500)
            return

        add(340 if start['liftUs']!=1740 else 60, 'Clear the work area', liftUs=1740)
        if action in ('take_driver','take_gripper','drop_tool'):
            dropping = action=='drop_tool'
            if dropping == (tool=='none'):
                raise ValueError('Check the tool dock first.')
            dock = tool if dropping else action[5:]
            # Both P09 receivers open toward local -Z. Increasing yaw moves
            # the T-key out along this tangent. Counter-rotate the empty wrist.
            angle = 80 if dock=='driver' else -45
            seat = dict(yawSteps=yaw(angle),spinSteps=0)
            mouth = dict(yawSteps=yaw(angle+5.4),spinSteps=round(5.4*4096/360))
            add(780,'Line up with '+('driver' if dock=='driver' else 'gripper')+' dock',
                wide=0,**(seat if dropping else mouth))
            if dropping:
                add(640,'Rest tool on ledges',liftUs=lift(-34))
                add(180,'Unlock wrist',tool='none')
                add(810,'Slide key out of receiver',**mouth)
            else:
                add(610,'Lower beside receiver',liftUs=lift(-34))
                add(810,'Slide key into receiver',**seat)
                add(180,'Lock wrist',tool=dock)
            add(580,'Lift clear',liftUs=1740)
            if not repair:
                add(720,'Return from dock',yawSteps=0,spinSteps=0)
                add(300,'Return to level',liftUs=1500)
            return
        if start['shift'] != SHIFT:
            raise ValueError('Choose the aligned fixture before starting.')

        if action in ('remove_gear','park_gear','take_gear','install_gear'):
            if tool!='gripper' or lid!='pad' or places!=['tray','tray']:
                raise ValueError('Open the housing before changing gears.')
            worn, donor = start['worn'], start['donor']
            # Hardware references are approximate. The donor is prepared open.
            transitions = {
                'remove_gear': (('motor','donor'),0,37.5,'worn','held','damaged gear'),
                'park_gear': (('held','donor'),51,21.2,'worn','nest','gear nest'),
                'take_gear': (('nest','donor'),38,37.5,'donor','held','donor motor'),
                'install_gear': (('nest','held'),0,37.5,'donor','motor','empty spindle'),
            }
            expected, angle, y, key, dest, station = transitions[action]
            if (worn,donor)!=expected:
                raise ValueError('Check the gear locations before continuing.')
            picking=dest=='held'
            add(800,'Move to '+station,yawSteps=yaw(angle),spinSteps=0,wide=0)
            add(570,'Approach '+station,liftUs=lift(y+6-59.116))
            add(420,'Lower onto hub' if picking else 'Seat gear',liftUs=lift(y-59.116))
            add(300,'Grip hub' if picking else 'Release gear',grip=int(picking),**{key:dest})
            add(390,'Lift off spindle' if picking else 'Withdraw jaws',liftUs=lift(y+7-59.116))
            add(450,'Lift clear',liftUs=1740)
            return

        if action in ('pick_cover','drop_cover','replace_cover'):
            if places!=['tray','tray'] or tool!='gripper':
                raise ValueError('Put both screws in the tray and take the gripper first.')
            if start['worn']!='motor' and start['donor']!='motor':
                raise ValueError('Install the replacement gear before closing.')
            picking = action=='pick_cover'
            if picking == (lid=='held'):
                raise ValueError('Check the cover position.')
            pad = lid=='pad' if picking else action=='drop_cover'
            add(680,'Move over pad' if pad else 'Move over motor',yawSteps=yaw(PAD if pad else 0),spinSteps=1024,wide=1)
            add(780,'Lower jaws',liftUs=lift((31.5 if pad else 42)-59.116-3.2))
            add(400,'Grip housing sides' if picking else 'Release housing',grip=int(picking),
                lid='held' if picking else ('pad' if pad else 'case'))
            add(840,'Lift cover' if picking else 'Lift clear',liftUs=1740)
            if not picking and not repair:
                add(460,'Park arm',yawSteps=0,spinSteps=0,wide=0)
                add(350,'Return to level',liftUs=1500)
            return

        if tool!='driver' or lid!='case':
            raise ValueError('Fit the screwdriver and replace the cover first.')
        if action=='drop_screw':
            if held is None:
                raise ValueError('Unscrew a fastener first.')
            places[held]='tray'
            add(600,'Carry screw to tray',yawSteps=yaw(TRAY[held]))
            add(720,'Lower over tray',liftUs=lift(36-TIP))
            add(270,'Release into tray',fall=1)
            add(1,'Screw in tray',places=places,fall=0)
            add(550,'Lift clear',liftUs=1740)
            if not repair:
                add(310,'Return to level',liftUs=1500)
            return

        i = int(action.endswith('_b'))
        loose = action.startswith('unscrew')
        if loose != (places[i]=='case'):
            raise ValueError('Check the selected screw position.')
        if places[i]=='tray':
            add(550,'Move over tray',yawSteps=yaw(TRAY[i]),spinSteps=0)
            add(670,'Pick up screw',liftUs=lift(29.5-TIP))
            places[i]='bit'
            add(180,'Hold screw',places=places.copy())
            add(650,'Lift from tray',liftUs=1740)
        add(550,'Line up with screw '+'AB'[i],yawSteps=yaw(ANGLE if i else -ANGLE),spinSteps=0)
        add(760,'Lower onto screw' if loose else 'Insert screw',liftUs=lift(HEAD-TIP+RISE*screws[i]))
        places[i]='case'
        add(300,'Seat the bit',places=places.copy())
        screws[i]=int(loose)
        add(2300,'Back out screw' if loose else 'Drive screw in',turns=-4 if loose else 4,
            screws=screws,liftUs=lift(HEAD-TIP+RISE*screws[i]))
        places[i]='bit' if loose else 'case'
        add(1,'Release threads',places=places.copy(),turns=0)
        add(740,'Lift screw' if loose else 'Withdraw bit',liftUs=1740)
        if not loose:
            add(280,'Return to level',liftUs=1500)

    def equip(tool):
        if frames[-1]['tool']!=tool:
            if frames[-1]['tool']!='none':
                run('drop_tool')
            run('take_'+tool)

    if repair and state['donor']!='donor':
        raise ValueError('The donor gear has already been used.')
    if op=='auto_strip' or repair:
        for i in range(2):
            if 'bit' in frames[-1]['places']:
                run('drop_screw')
            if frames[-1]['places'][i]=='case':
                equip('driver')
                run('unscrew_'+'ab'[i])
                run('drop_screw')
        if frames[-1]['lid']=='case':
            equip('gripper')
            run('pick_cover')
        if frames[-1]['lid']=='held':
            run('drop_cover')
    if repair:
        equip('gripper')
        for operation in ('remove_gear','park_gear','take_gear','install_gear'):
            run(operation)
    if op=='auto_build' or repair:
        if frames[-1]['lid']!='case':
            equip('gripper')
            if frames[-1]['lid']=='pad':
                run('pick_cover')
            run('replace_cover')
        if 'bit' in frames[-1]['places']:
            run('screw_'+'ab'[frames[-1]['places'].index('bit')])
        for i in range(2):
            if frames[-1]['places'][i]=='tray':
                equip('driver')
                run('screw_'+'ab'[i])
    elif op!='auto_strip':
        run(op)
    if not step:
        raise ValueError('This job is already complete.')
    return frames


def sample(frames, ms):
    prev = frames[0]
    for end in frames[1:]:
        if ms < end['ms']:
            t = max(0,ms/end['ms'])
            def lerp(a,b):
                return a+(b-a)*t
            p = {k:round(lerp(prev[k],end[k])) for k in AXES}
            for k in ('shift','turns','grip','fall','wide'):
                p[k]=lerp(prev[k],end[k])
            # Whole turns index to zero without spinning backwards.
            if end['ms']==1:
                p['turns']=prev['turns']
                p['fall']=prev['fall']
            p.update(worn=prev['worn'],donor=prev['donor'],tool=prev['tool'],lid=prev['lid'],places=prev['places'],
                     screws=[lerp(a,b) for a,b in zip(prev['screws'],end['screws'])])
            p.update({k:end[k] for k in ('step','action','phase','title')})
            return p, False
        ms -= end['ms']
        prev = end
    return prev, True
