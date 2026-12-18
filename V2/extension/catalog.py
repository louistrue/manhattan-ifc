from pathlib import Path
labels={'empire':'Empire State Building','aspire':'One World Trade Center','centralpark':'Central Park Tower','chrysler':'Chrysler Building','cps220':'220 Central Park South','edge':'30 Hudson Yards','one57':'One57','park432':'432 Park Avenue','rainbow':'30 Rockefeller Plaza','steinway':'111 West 57th Street','summit':'One Vanderbilt','west53':'53 West 53rd Street','woolworth':'Woolworth Building','wtc3':'3 World Trade Center','wtc4':'4 World Trade Center'}
new=list(labels)[2:]
def folder(slug):return Path('extension')/slug
def mesh(slug):return folder(slug)/(slug+'.jsonl')
