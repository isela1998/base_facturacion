var tableDeviceDiagnostic;

function getData2(id) {
  tbComment = $('#data2').DataTable({
    ordering: true,
    order: [[0, 'desc']],
    searching: false,
    paging: true,
    info: false,
    pagingType: 'simple_numbers',
    responsive: true,
    autoWidth: false,
    destroy: true,
    deferRender: true,
    ajax: {
      url: window.location.pathname,
      type: 'POST',
      data: {
        sede: '',
        action: 'searchdata2',
        id: id,
      },
      dataSrc: '',
    },
    dom: '<"myCustomClass"f>rt<"bottom"lp><"clear">',
    columns: [
      { data: 'id' },
      { data: 'datehour' },
      { data: 'deviceDiagnostic.status' },
      { data: 'observation' },
      { data: 'id' },
    ],
    columnDefs: [
      {
        targets: [-3],
        class: 'text-center',
        render: function (data, type, row){
          let status = ''
          if(data == '1') status = 'DIAGNÓSTICO'
          else if(data == '2') status = 'PRESUPUESTO'
          else if(data == '3') status = 'PRESUPUESTO RECHAZADO'
          else if(data == '4') status = 'PENDIENTE POR REPARAR'
          else if(data == '5') status = 'EN ESPERA DE REPUESTO'
          else if(data == '6') status = 'LISTO PARA ENTREGAR'
          else if(data == '7') status = 'ENTREGADO AL CLIENTE'
          else status = 'INGRESADO'
          return status
        }
      },
      {
        targets: [-1],
        class: 'text-center',
        orderable: false,
        render: function (data, type, row) {
          let buttons = ''
          if(row.sale == undefined){
            buttons += '<a data-title="Eliminar" href="#" rel="delete" type="button" class="btn btn-secondary btn-smp"><i class="fas text-white fa-trash"></i></a> ';  
          }
          return buttons
        },
      },
    ],
  });
  $('#modalDetails').modal('show');
}

function getData(start, end, all) {
  tableDeviceDiagnostic = $('#data').DataTable({
    ordering: true,
    order: [[1, 'desc']],
    searching: true,
    paging: true,
    info: false,
    pageLength: 20,
    pagingType: 'simple_numbers',
    responsive: true,
    autoWidth: false,
    destroy: true,
    deferRender: true,
    ajax: {
      url: window.location.pathname,
      type: 'POST',
      data: {
        sede: '',
        action: 'searchdata',
        start: start,
        end: end,
        all: all,
      },
      dataSrc: '',
    },
    columns: [
      { data: 'datejoined' },
      { data: 'client' },
      { data: 'device' },
      { data: 'comments' },
      { data: 'status' },
      { data: 'id' },
    ],
    dom: '<"myCustomClass"f>rt<"bottom"lp><"clear">',
    fnDrawCallback: function () {
      $("input[type='search']").attr('id', 'searchBox');
      $("input[type='search']").attr('autocomplete', 'off');
      $("select[name='data_length'], #searchBox").removeClass('input-sm');
      $('#searchBox').css('width', '350px').focus();
      $('#data').removeClass('dataTables_filter');
    },
    columnDefs: [
      {
        targets: [-5],
        render: function (data, type, row){
          return data.names + ' ' + data.identity + '-' + data.ci
        }
      },
      {
        targets: [-4],
        render: function (data, type, row){
          let deviceInfo = ''
          let device = data.name + ' - ' + row.brand + ' - ' + row.model + '<br><br>';

          let turn_on = '';
          if(row.turn_on == '1'){ turn_on = 'Sí'} else { turn_on = 'No'}
          let working_os = '';
          if(row.working_os == '1'){ working_os = 'Sí'} else { working_os = 'No'}
          let display = '';
          if(row.display == '1'){ display = 'Sí'} else { display = 'No'}
          let charger = '';
          if(row.charger == '1'){ charger = 'Sí'} else { charger = 'No'}
          
          let power_supply = '';
          if (row.power_supply.trim() != "") {
            power_supply = row.power_supply.trim();
          } else {
            power_supply = 'N/A';
          }
          
          let ram = '';
          if(row.ram){ ram = row.ram} else { ram = 'N/A'}
          let disk = '';
          if(row.disk){ disk = row.disk} else { disk = 'N/A'}

          if (data.name == "IMPRESORA") {
            deviceInfo = `<div>
              <p>¿Enciende?: ${turn_on}<br>
              ¿Tiene cargardor?: ${charger}<br>
              </p></div>`
          }else {
            deviceInfo = `<div>
              <p>¿Enciende?: ${turn_on}<br>
              ¿Inicia S.O.?: ${working_os}<br>
              ¿Da vídeo?: ${display}<br>
              ¿Tiene cargardor/cable?: ${charger}<br>
              Detalles de la fuente de poder: ${power_supply}<br>
              Descripción de memorias RAM: ${ram}<br>
              Descripción de disco duro: ${disk}
              </p></div>`;
          }
          return device + ' ' +deviceInfo;
        }
      },
      {
        targets: [-2],
        class: 'text-center',
        render: function (data, type, row){
          let status = ''
          if(data == '1') status = 'DIAGNÓSTICO'
          else if(data == '2') status = 'PRESUPUESTO'
          else if(data == '3') status = 'PRESUPUESTO RECHAZADO'
          else if(data == '4') status = 'PENDIENTE POR REPARAR'
          else if(data == '5') status = 'EN ESPERA DE REPUESTO'
          else if(data == '6') status = 'LISTO PARA ENTREGAR'
          else if(data == '7') status = 'ENTREGADO AL CLIENTE'
          else status = 'INGRESADO'
          return status
        }
      },
      {
        targets: [-1],
        class: 'text-center',
        orderable: false,
        render: function (data, type, row) {
          let buttons =
            '<a href="#" rel="comments" data-title="Comentarios" type="button" class="btn btn-info btn-smp btn-flat"><i class="fas text-dark fa-plus"></i></a> ';
            buttons += `<a href="#" onclick="getData2(${data})" data-title="Historial" type="button" class="btn btn-warning btn-smp btn-flat"><i class="fas text-dark fa-history"></i></a> `;
            buttons += `<a href="#" rel="pdfInvoice" data-title="Recibo" type="button" class="btn btn-secondary btn-smp btn-flat"><i class="fas text-dark fa-download"></i></a> `;
          return buttons;
        },
      },
    ],
    initComplete: function (settings, json) {},
  });
}

$(function () {
  $('#i_card_title').removeClass().addClass('text-dark fas fa-city');
  $('#i_card_title2').removeClass().addClass('text-dark fas fa-shopping-cart');

  $('.btnAdd').on('click', function () {
    $('form')[0].reset();
    document.getElementById('btn_submit').innerHTML =
      '<i class="fas fa-save"></i> Guardar';
    $('input[name="action"]').val('add');
    $('#client').val(null).trigger('change.select2');

    InputHidden('');
    $('#modalDeviceDiagnostic').modal('show');
  });

  $('.btnAddClient').on('click', function () {
      $('#formClient')[0].reset();
      $('#modalDeviceDiagnostic').modal('hide');
      $('#modalClient').modal('show');
  });

  $('#datejoined').datetimepicker({
    format: 'YYYY-MM-DD',
    date: moment().format('YYYY-MM-DD'),
    locale: 'es',
  });

  $('#date_end').datetimepicker({
    format: 'YYYY-MM-DD',
    date: moment().format('YYYY-MM-DD'),
    locale: 'es',
  });

  $('#input-date').datetimepicker({
    format: 'YYYY-MM-DD',
    date: moment().format('YYYY-MM-DD'),
    locale: 'es',
  });

  $('#input-date-2').datetimepicker({
    format: 'YYYY-MM-DD',
    date: moment().format('YYYY-MM-DD'),
    locale: 'es',
  });

  $('#input-date, #input-date-2').on('change', function () {
    let start = $('input[name="input-date"]').val();
    let end = $('input[name="input-date-2"]').val();
    console.log(start,end)
    getData(start, end, gettAll());
  });

  $('#id_method_pay, #totalPayment').on('change keyup', function () {
    getDifference();
  });

  let start = $('input[name="input-date"]').val();
  let end = $('input[name="input-date-2"]').val();

  $('select[name="client"]')
      .select2({
        theme: 'bootstrap4',
        language: 'es',
        ajax: {
          delay: 10,
          type: 'POST',
          url: window.location.pathname,
          data: function (params) {
            let queryParameters = {
              term: params.term,
              action: 'search_client',
            };
            return queryParameters;
          },
          processResults: function (data) {
            return {
              results: data,
            };
          },
        },
        placeholder: 'Búsqueda por Nombre/Cédula/RIF',
        minimunInputLength: 2,
      })
      .on('select2:select', function (e) {
        let data = e.params.data;
        $('select[name="client"]').val(data.id);
      });

  $('select[name="device"]').on('change', function() {
    let deviceName = $(this).find('option:selected').text();
    InputHidden(deviceName);
  });

  InputHidden('');
  getData(start, end, gettAll());
});

$(function () {
  $('.btn-report-credit').on('click', function () {
    let start = $('input[name="input-date"]').val();
    let end = $('input[name="input-date-2"]').val();
    window.open(`/panel/ventas/creditos/reporte/pdf/${start}/${end}/`);
  });
});

$(function () {
   $('#data tbody')
    .on('click', 'a[rel="comments"]', function () {
      $('form')[1].reset();
      let tr = tableDeviceDiagnostic.cell($(this).closest('td, li')).index();
      let data = tableDeviceDiagnostic.row(tr.row).data();
      $('input[name="idDevice"]').val(data.id);
      $('select[name="status"]').val(data.status);
      $('#modalCommentsDiagnostic').modal('show');
    })
    .on('click', 'a[rel="details"]', function () {
      let tr = tableDeviceDiagnostic.cell($(this).closest('td, li')).index();
      let data = tableDeviceDiagnostic.row(tr.row).data();
      details_vents(data);
      $('#modalDetails').modal('show');
    })
    .on('click', 'a[rel="pdfInvoice"]', function () {
      let tr = tableDeviceDiagnostic.cell($(this).closest('td, li')).index();
      let data = tableDeviceDiagnostic.row(tr.row).data();
      window.open(`/panel/diagnosticos/pdf/${data.id}/`, '_blank');
    });

  $('#data2 tbody')
    .on('click', 'a[rel="delete"]', function () {
      let tr = tbComment.cell($(this).closest('td, li')).index();
      let data = tbComment.row(tr.row).data();
      let parameters = new FormData();
      parameters.append('action', 'deleteItem');
      parameters.append('id', data.id);
      submit_with_ajax_msj(
        window.location.pathname,
        'Notificación',
        '¿Estas seguro de realizar eliminar el siguiente registro?',
        parameters,
        function () {
          alertSweetSuccess('Listado de observaciones actualizado');
          setTimeout(tbComment.ajax.reload(), 5000);
        }
      );
  });

});

function InputHidden(deviceName){

  document.getElementById('label_turn_on').hidden = true;
  document.getElementById('id_turn_on').hidden = true;
  document.getElementById('id_turn_on').required = false;

  document.getElementById('label_working_os').hidden = true;
  document.getElementById('id_working_os').hidden = true;
  document.getElementById('id_working_os').required = false;


  document.getElementById('label_display').hidden = true;
  document.getElementById('id_display').hidden = true;
  document.getElementById('id_display').required = false;


  document.getElementById('label_ram').hidden = true;
  document.getElementById('id_ram').hidden = true;
  document.getElementById('id_ram').required = false;


  document.getElementById('label_disk').hidden = true;
  document.getElementById('id_disk').hidden = true;
  document.getElementById('id_disk').required = false;


  document.getElementById('label_charger').hidden = true;
  document.getElementById('id_charger').hidden = true;
  document.getElementById('id_charger').required = false;


  document.getElementById('label_power_supply').hidden = true;
  document.getElementById('id_power_supply').hidden = true;
  document.getElementById('id_power_supply').required = false;


  document.getElementById('label_status').hidden = true;
  document.getElementById('id_status').hidden = true;
  document.getElementById('id_status').required = false;


  if(deviceName == "COMPUTADORA" || deviceName == "LAPTOP"){
    document.getElementById('label_turn_on').hidden = false;
    document.getElementById('id_turn_on').hidden = false;
    document.getElementById('id_turn_on').required = true;


    document.getElementById('label_working_os').hidden = false;
    document.getElementById('id_working_os').hidden = false;
    document.getElementById('id_working_os').required = true;


    document.getElementById('label_display').hidden = false;
    document.getElementById('id_display').hidden = false;
    document.getElementById('id_display').required = true;


    document.getElementById('label_ram').hidden = false;
    document.getElementById('id_ram').hidden = false;
    document.getElementById('id_ram').required = true;


    document.getElementById('label_disk').hidden = false;
    document.getElementById('id_disk').hidden = false;
    document.getElementById('id_disk').required = true;


    if (deviceName == "COMPUTADORA"){
      document.getElementById('label_power_supply').hidden = false;
      document.getElementById('id_power_supply').hidden = false;
      document.getElementById('id_power_supply').required = true;

    } 

    if (deviceName == "LAPTOP"){
      document.getElementById('label_charger').hidden = false;
      document.getElementById('id_charger').hidden = false;
      document.getElementById('id_charger').required = true;

    } 
  } else if(deviceName == "IMPRESORA"){
    document.getElementById('label_turn_on').hidden = false;
    document.getElementById('id_turn_on').hidden = false;
    document.getElementById('id_turn_on').required = true;


    document.getElementById('label_charger').hidden = false;
    document.getElementById('id_charger').hidden = false;
    document.getElementById('id_charger').required = true;

  } 
}

function searchAll(){
  let start = $('input[name="input-date"]').val();
  let end = $('input[name="input-date-2"]').val();
  getData(start, end, gettAll());
}

function gettAll() {
  let result = 0;
  const checkbox = document.getElementById('getAll');

  if (checkbox && checkbox.checked) { 
    result = 1;
    document.getElementById('groupDate').style.setProperty("display", "none", "important");
  } else {
    document.getElementById('groupDate').style.display = "block";
  }
  
  return result;
}

function getReceipt(data) {
alert(data)
}

$(function () {
  $('#formDeviceDiagnostic').on('submit', function (e) {
    e.preventDefault();
    let btnSubmit = $(this).find('button[type="submit"]');
    
    // Control de botón de envío
    btnSubmit.prop('disabled', true).html('<i class="fas fa-spinner fa-spin"></i> Procesando...');

    // Send Data
    let parameters = new FormData(this);
    submit_with_ajax_with_error(window.location.pathname, parameters, function () {
      $('#modalDeviceDiagnostic').modal('hide');
      alertSweetSuccess('Dispositivo registrado con éxito');
      setTimeout(tableDeviceDiagnostic.ajax.reload(), 5000);
      btnSubmit.prop('disabled', false).text('Registrar');
    },
    function (error) {
      btnSubmit.prop('disabled', false).text('Registrar');
    });
  }); 
  
  $('#formCommentsDiagnostic').on('submit', function (e) {
    e.preventDefault();
    let btnSubmit = $(this).find('button[type="submit"]');
    
    // Control de botón de envío
    btnSubmit.prop('disabled', true).html('<i class="fas fa-spinner fa-spin"></i> Procesando...');

    // Send Data
    let parameters = new FormData(this);
    submit_with_ajax_with_error(window.location.pathname, parameters, function () {
      $('#modalCommentsDiagnostic').modal('hide');
      setTimeout(tableDeviceDiagnostic.ajax.reload(), 5000);
      alertSweetSuccess('Observación registrada con éxito');
      btnSubmit.prop('disabled', false).text('Registrar');
    },
    function (error) {
      btnSubmit.prop('disabled', false).text('Registrar');
    });
  });

  $('#formClient').on('submit', function (e) {
    e.preventDefault();
    convertToUpperCase();
    let parameters = new FormData(this);
    parameters.append('action', 'addClient');
    submit_with_ajax(window.location.pathname, parameters, function (response) {
      console.log(response);
      let option =
        '<option value="' +
        response.id +
        '">' +
        response.names +
        ' ' +
        response.ci +
        ' </option>';
      document
        .getElementById('client')
        .insertAdjacentHTML('beforeend', option);

      $('select[name="client"]').val(response.id);
      document.getElementById('select2-client-container').innerHTML =
        response.names + ' ' + response.ci;
      $('#modalClient').modal('hide');
      $('#modalDeviceDiagnostic').modal('show');
      alertSweetSuccess('Cliente registrado con éxito');
    });
  });
});
