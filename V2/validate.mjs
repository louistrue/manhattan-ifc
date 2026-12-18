import {validateCommand} from '@ifc-lite/cli/dist/commands/validate.js'
await validateCommand([process.argv[2],'--json'])
process.stdout.write('',()=>process.exit(process.exitCode??0))
