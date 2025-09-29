from flask import jsonify

def pydantic_validattion_handler(ve):
	error_details = []
	for error in ve.errors():
	    if 'ctx' in error:
	        error_message = str(error['ctx']['error'])
	    else:
	        error_message = error['msg']

	    error_details.append({
	        "type": error['type'],
	        "loc": error['loc'],
	        "msg": error_message,
	        "input": error.get('input'),
	        "url": error.get('url')
	    })
	return jsonify({"message": "Validation error occurred", "error": error_details}), 400
